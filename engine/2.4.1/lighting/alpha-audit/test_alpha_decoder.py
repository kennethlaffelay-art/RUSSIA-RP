import json,unittest
from pathlib import Path
import numpy as np
from audit_alpha import exact_bc3_alpha,m

def block(a0,a1,indices):
 assert len(indices)==16 and all(0<=i<=7 for i in indices)
 packed=sum(int(i)<<(3*n)for n,i in enumerate(indices))
 return bytes((a0,a1))+packed.to_bytes(6,'little')+bytes(8)

class AlphaDecoderTests(unittest.TestCase):
 def test_opaque_endpoint_all_logical_pixels(self):
  a,r=exact_bc3_alpha(block(255,0,[0]*16),4,4);self.assertTrue(np.all(a==255*35));self.assertEqual(r[:2],bytes((255,0)))
 def test_opaque_explicit_code_in_six_alpha_mode(self):
  a,_=exact_bc3_alpha(block(10,20,[7]*16),4,4);self.assertTrue(np.all(a==255*35))
 def test_zero_explicit_code_in_six_alpha_mode(self):
  a,_=exact_bc3_alpha(block(10,20,[6]*16),4,4);self.assertTrue(np.all(a==0))
 def test_other_constant_endpoint(self):
  a,_=exact_bc3_alpha(block(173,0,[0]*16),4,4);self.assertTrue(np.all(a==173*35))
 def test_seven_interval_exact_rational(self):
  a,r=exact_bc3_alpha(block(230,0,[2]*16),4,4);self.assertTrue(np.all(a==5*6*230));b,_=exact_bc3_alpha(r+bytes(8),4,4);self.assertTrue(np.array_equal(a,b))
 def test_five_interval_exact_palette(self):
  a,_=exact_bc3_alpha(block(0,255,[3]*16),4,4);self.assertTrue(np.all(a==102*35))
 def test_all_indices_and_modes_crosscheck_independent_pillow_decoder(self):
  for a0,a1 in((247,13),(13,247),(128,128)):
   raw=block(a0,a1,list(range(8))*2);exact,_=exact_bc3_alpha(raw,4,4);rgba=m.decode(0x83f3,4,4,raw)
   self.assertLessEqual(int(np.abs(rgba[:,:,3].astype(np.int16)-((exact+17)//35).astype(np.int16)).max()),1)
 def test_block_spatial_order_and_edges(self):
  a,_=exact_bc3_alpha(block(17,0,[0]*16)+block(128,0,[0]*16),8,4)
  self.assertTrue(np.all(a[:,:4]==17*35));self.assertTrue(np.all(a[:,4:]==128*35))
 def test_padding_does_not_count_as_authored_image_pixels(self):
  indices=[1]*16
  for n in(0,1,2,4,5,6):indices[n]=0
  a,_=exact_bc3_alpha(block(255,9,indices),3,2);self.assertEqual(a.shape,(2,3));self.assertTrue(np.all(a==255*35))
 def test_truncated_block_rejected(self):
  with self.assertRaises(ValueError):exact_bc3_alpha(bytes(15),4,4)

if __name__=='__main__':
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(AlphaDecoderTests)
 result=unittest.TextTestRunner(verbosity=2).run(suite)
 Path(__file__).with_name('alpha-decoder-test-report.json').write_text(json.dumps({'schema':'rrp-bc3-alpha-decoder-tests-v1','tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'passed':result.wasSuccessful(),'fixturesSyntheticOnly':True},indent=2)+'\n')
 raise SystemExit(0 if result.wasSuccessful() else 1)
