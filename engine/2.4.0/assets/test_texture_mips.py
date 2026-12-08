"""Executable malformed-input and color/alpha math regression fixtures."""
import io
import json
import pathlib
import struct
import unittest

import numpy as np
from PIL import Image

import texture_mips as m


class TextureMipsTests(unittest.TestCase):
    def test_s3tc_minimum_blocks_and_NPOT_sizes(self):
        self.assertEqual([m.mip_size(0x83f0, x, x) for x in (4, 2, 1, 5)], [8, 8, 8, 32])
        self.assertEqual([m.mip_size(0x83f3, x, x) for x in (4, 2, 1, 5)], [16, 16, 16, 64])

    def test_unknown_format_rejected(self):
        with self.assertRaises(ValueError):
            m.mip_size(0x8d64, 4, 4)

    def test_dimension_budget(self):
        for w, h in ((0, 4), (4, 0), (4097, 4)):
            with self.assertRaises(ValueError):
                m.mip_size(0x83f0, w, h)

    def test_full_chain_rectangular(self):
        self.assertEqual(list(m.dimensions(8, 2)), [(8, 2), (4, 1), (2, 1), (1, 1)])

    def test_native_BC1_RGB_does_not_invent_transparency(self):
        raw = struct.pack('<HHI', 0, 0xffff, 0xffffffff)
        actual = m.decode(0x83f0, 4, 4, raw)
        self.assertTrue(np.all(actual[..., 3] == 255))
        self.assertTrue(np.all(actual[..., :3] == 0))

    def test_RGB565_known_endian_vector(self):
        raw = struct.pack('<HHHH', 0xf800, 0x07e0, 0x001f, 0xffff)
        rgba = m.decode(0x8363, 2, 2, raw)
        self.assertEqual(rgba.reshape(-1, 4).tolist(), [[255, 0, 0, 255], [0, 255, 0, 255], [0, 0, 255, 255], [255, 255, 255, 255]])
        self.assertEqual(m.encode(0x8363, rgba), raw)

    def test_linear_white_black_average_is_188(self):
        data = np.array([[[0, 0, 0, 255], [255, 255, 255, 255]], [[255, 255, 255, 255], [0, 0, 0, 255]]], dtype=np.uint8)
        raw = m.encode(0x8363, data)
        chain, levels = m.build_chain(0x8363, 2, 2, raw)
        color = m.decode(0x8363, 1, 1, chain[8:])[0, 0]
        self.assertTrue(np.all(np.abs(color[:3].astype(int) - 188) <= 3), color)
        self.assertEqual(color[3], 255)

    def test_sRGB_roundtrip_all_8bit_values(self):
        values = np.arange(256, dtype=np.uint8)
        self.assertTrue(np.array_equal(values, m.to_srgb(m.to_linear(values))))

    def test_alpha_filter_does_not_add_black_fringe(self):
        data = np.array([[[255, 0, 0, 255], [0, 0, 0, 0]], [[255, 0, 0, 255], [0, 0, 0, 0]]], dtype=np.uint8)
        top = m.encode(0x83f3, data)
        chain, levels = m.build_chain(0x83f3, 2, 2, top)
        color = m.decode(0x83f3, 1, 1, chain[16:])[0, 0]
        self.assertGreaterEqual(int(color[0]), 247)
        self.assertEqual(color[1:3].tolist(), [0, 0])
        self.assertLessEqual(abs(int(color[3]) - 128), 1)

    def test_fully_transparent_is_finite(self):
        top = m.encode(0x83f3, np.zeros((4, 4, 4), dtype=np.uint8))
        chain, levels = m.build_chain(0x83f3, 4, 4, top)
        self.assertTrue(np.all(m.decode(0x83f3, 1, 1, chain[-16:]) == 0))
        self.assertTrue(all(np.isfinite(x.get('premultipliedLinearRGB_MAE', 0)) for x in levels))

    def test_top_block_and_all_small_mip_tails_preserved(self):
        for fmt, block in ((0x83f0, 8), (0x83f3, 16)):
            data = np.full((4, 4, 4), (41, 98, 197, 200), dtype=np.uint8)
            top = m.encode(fmt, data)
            chain, levels = m.build_chain(fmt, 4, 4, top)
            self.assertEqual(chain[:block], top)
            self.assertEqual(len(chain), block * 3)
            self.assertEqual([(x['width'], x['height']) for x in levels], [(4, 4), (2, 2), (1, 1)])

    def test_codec_is_deterministic(self):
        rgba = np.arange(16 * 16 * 4, dtype=np.uint16).astype(np.uint8).reshape(16, 16, 4)
        for fmt in m.FORMATS:
            self.assertEqual(m.encode(fmt, rgba), m.encode(fmt, rgba.copy()))

    def test_native_BC_minimum_block_is_identical_at_4_2_1(self):
        rgba = np.zeros((16, 16, 4), dtype=np.uint8)
        rgba[..., 3] = 255
        rgba[:8, :, :3] = 255
        top = m.encode(0x83f0, rgba)
        chain, levels = m.build_chain(0x83f0, 16, 16, top)
        self.assertEqual(chain[:len(top)], top)
        self.assertEqual(chain[-24:-16], chain[-16:-8])
        self.assertEqual(chain[-16:-8], chain[-8:])
        actual = m.decode(0x83f0, 4, 4, chain[-24:-16])
        self.assertTrue(np.all(np.abs(actual[..., :3].astype(int) - 188) <= 7))
        self.assertTrue(all(x['nativeSharedMinimumBCBlock'] for x in levels[-3:]))

    def test_native_rectangular_BC_minimum_block_is_shared(self):
        rgba = np.full((8, 64, 4), (198, 71, 20, 255), dtype=np.uint8)
        chain, levels = m.build_chain(0x83f0, 64, 8, m.encode(0x83f0, rgba))
        self.assertEqual(chain[-24:-16], chain[-16:-8])
        self.assertEqual(chain[-16:-8], chain[-8:])
        self.assertEqual([(x['width'], x['height']) for x in levels[-3:]], [(4, 1), (2, 1), (1, 1)])

    def test_NPOT_generator_rejected(self):
        with self.assertRaises(ValueError):
            m.reduce_box(np.zeros((5, 5, 4), dtype=np.float32))

    def test_truncated_rle_and_empty_runs_rejected(self):
        for body in (b'', b'\xff\0\0\0\xff\x02abc', b'\xff\0\0\0abc', b'\xff\0\0\0\xff\0abcdefgh'):
            with self.assertRaises(ValueError):
                m.unrle(body, 8)

    def test_RLE_known_literal_repeat_vector(self):
        self.assertEqual(m.unrle(b'\xff\0\0\0abcdefgh\xff\x02ijklmnop', 8), b'abcdefghijklmnopijklmnop')

    def test_RLE_expansion_budget(self):
        previous = m.MAX_RECORD
        try:
            m.MAX_RECORD = 16
            with self.assertRaises(ValueError):
                m.unrle(b'\xff\0\0\0\xff\x03abcdefgh', 8)
        finally:
            m.MAX_RECORD = previous

    def test_declared_full_chain_requires_1x1_tail(self):
        body = b'\0' * 4 + b'abcdefgh' * 2
        record = struct.pack('<HHHHI', 1, 0x83f0, 4, 0x8004, len(body)) + body
        with self.assertRaises(ValueError):
            m.parse_record(record)

    def test_protected_semantic_and_data_names(self):
        for name in ('remaptoner', 'plate_ru', 'nissan_gtr34_lights', 'coat_normal', 'body_roughness', 'trim_mask'):
            self.assertTrue(m.PROTECTED.search(name))
        for name in ('prop_metal_grey2', 'gob_glass', 'body_carbon', 'dag_head'):
            self.assertFalse(m.PROTECTED.search(name))


if __name__ == '__main__':
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(TextureMipsTests))
    m.write_json(m.HERE / 'unit-test-report.json', {'passed': result.wasSuccessful(), 'tests': result.testsRun,
                 'failures': len(result.failures), 'errors': len(result.errors),
                 'source': m.file_pin(pathlib.Path(__file__)), 'generator': m.file_pin(pathlib.Path(m.__file__))})
    raise SystemExit(0 if result.wasSuccessful() else 1)
