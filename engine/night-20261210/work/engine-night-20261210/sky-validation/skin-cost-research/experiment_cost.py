"""OFF CPU-compiler feasibility experiment, not ANGLE translation or GPU qualification."""
from pathlib import Path
from datetime import datetime, timezone
import ctypes as C, hashlib, importlib.util, json, re, sys
sys.dont_write_bytecode = True
R = Path(__file__).resolve().parent
N = R.parents[1]
W = N.parents[1]
A = N / 'source-audit'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def replace1(text, a, b):
    assert text.count(a) == 1, (a, text.count(a))
    return text.replace(a, b)


def main():
    original_path = A / 'dxbc-cost/candidate-v2.hlsl'
    original = original_path.read_bytes()
    assert sha(original) == '0bc581812716dae9bc87aa676e97931951d8dcabde51f9e5a2f41d21fdc5858c'
    source = original.decode()
    signature = 'float3 f_rrpN_SkinTransform(in float3x3 _objectMatrix, in float3x3 _boneRows, in float3 _normal)'
    start = source.index(signature)
    end = source.index('\nstruct VS_INPUT', start)
    old = source[start:end]
    pre = old.split('if (((_os5664 > 0.0) && (_bs5665 > 0.0)))')[0]
    pre = pre.replace('float3 _result5660 = {0.0, 0.0, 0.0};\n', '').replace('bool _corrected5661 = {false};\n', '')
    fall = 'return f_rrpN_Transform(_objectMatrix, mul(_normal, transpose(_boneRows)));'
    math1 = old.split('float3x3 _b5666 = ')[1].split('if ((_ms5670 > 0.0))')[0]
    math1 = 'float3x3 _b5666 = ' + math1
    math2 = old.split('float3x3 _a5671 = ')[1].split('if ((abs(_determinant5675) > 1e-06))')[0]
    math2 = 'float3x3 _a5671 = ' + math2
    final = old.split('float s1634 = {0};')[1].split('(_corrected5661 = true);')[0]
    final = 'float s1634 = {0};' + final
    final = final.replace('(_result5660 = ', 'return ').replace(' * s1634));', ' * s1634);')
    early = pre + 'if (!((_os5664 > 0.0) && (_bs5665 > 0.0))) { ' + fall + ' }\n' + math1
    early += 'if (!(_ms5670 > 0.0)) { ' + fall + ' }\n' + math2
    early += 'if (!(abs(_determinant5675) > 1e-06)) { ' + fall + ' }\n' + final + '\n}\n'
    variants = {'frozen-control': source, 'early-return': source[:start] + early + source[end:]}
    for label, s in list(variants.items()):
        candidate = replace1(s, '(_boneRows / _bs5665)', '(_boneRows * rcp(_bs5665))')
        candidate = replace1(candidate, '(_objectMatrix / _os5664)', '(_objectMatrix * rcp(_os5664))')
        candidate = replace1(candidate, '(_combined5668 / _ms5670)', '(_combined5668 * rcp(_ms5670))')
        variants[label + '-reciprocal'] = candidate
    # This candidate merely sinks the two cofactors unused by determinant; all
    # arithmetic expressions and the exact determinant threshold remain intact.
    c1c2 = 'float3 _c15673 = cross(_a5671[2], _a5671[0]);\nfloat3 _c25674 = cross(_a5671[0], _a5671[1]);\n'
    sink = replace1(source, c1c2, '')
    sink = replace1(sink, 'if ((abs(_determinant5675) > 1e-06))\n{', 'if ((abs(_determinant5675) > 1e-06))\n{\n' + c1c2)
    variants['cofactor-sink'] = sink
    helper_path = A / 'measure_dxbc_cost.py'
    spec = importlib.util.spec_from_file_location('rrp_cost_blob_plumbing_ro', helper_path)
    h = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(h)
    compiler_path = Path('C:/Windows/System32/D3DCompiler_47.dll')
    assert sha(compiler_path.read_bytes()) == '0f89c19165fd83a05e39bea601a06007e6a8814d55e2adf913902926231f843e'
    compiler = C.WinDLL(str(compiler_path))
    compile = compiler.D3DCompile
    compile.restype = C.c_long
    compile.argtypes = [C.c_void_p, C.c_size_t, C.c_char_p, C.c_void_p, C.c_void_p, C.c_char_p, C.c_char_p, C.c_uint, C.c_uint, C.POINTER(C.c_void_p), C.POINTER(C.c_void_p)]
    disassemble = compiler.D3DDisassemble
    disassemble.restype = C.c_long
    disassemble.argtypes = [C.c_void_p, C.c_size_t, C.c_uint, C.c_char_p, C.POINTER(C.c_void_p)]
    out = R / 'compiled'
    out.mkdir(exist_ok=True)
    rows = []
    for name, text in variants.items():
        b = text.encode()
        path = out / (name + '.hlsl')
        assert not path.exists()
        path.write_bytes(b)
        code, error = C.c_void_p(), C.c_void_p()
        buffer = C.create_string_buffer(b)
        result = compile(buffer, len(b), name.encode(), None, None, b'main', b'vs_5_0', 0, 0, C.byref(code), C.byref(error))
        warnings = h.blob_bytes(error) if error else b''
        h.release(error)
        (out / (name + '.compiler.txt')).write_bytes(warnings)
        assert result == 0, (name, warnings.decode(errors='replace'))
        bytecode = h.blob_bytes(code)
        assembly = C.c_void_p()
        bc = C.create_string_buffer(bytecode)
        assert disassemble(bc, len(bytecode), 0, None, C.byref(assembly)) == 0
        asm = h.blob_bytes(assembly)
        h.release(assembly)
        h.release(code)
        (out / (name + '.dxbc')).write_bytes(bytecode)
        (out / (name + '.asm.txt')).write_bytes(asm)
        slots = int(re.search(rb'// approximately (\d+) instruction slots used', asm, re.I)[1])
        registers = int(re.search(rb'dcl_temps (\d+)', asm)[1])
        rows.append({'variant': name, 'instructionSlots': slots, 'temporaryRegisters': registers,
                     'HLSLSHA256': sha(b), 'DXBCSHA256': sha(bytecode), 'assemblySHA256': sha(asm),
                     'compilerWarnings': warnings.decode(errors='replace'),
                     'arithmeticPreservation': 'unchanged expressions/gates, control-flow-only' if name in ('early-return', 'cofactor-sink') else
                         'reciprocal multiplication changes floating-point operations' if name.endswith('-reciprocal') else 'frozen control'})
    assert rows[0]['instructionSlots'] == 152 and rows[0]['temporaryRegisters'] == 14
    result = {'schema': 'rrp-skin-cost-OFF-host-compiler-feasibility-v1',
              'createdUTC': datetime.now(timezone.utc).isoformat(), 'status': 'compiled-not-qualified',
              'sourceBinding': {original_path.relative_to(W).as_posix(): sha(original),
                                helper_path.relative_to(W).as_posix(): sha(helper_path.read_bytes()),
                                Path(__file__).relative_to(W).as_posix(): sha(Path(__file__).read_bytes())},
              'compilerDLLSHA256': sha(compiler_path.read_bytes()), 'target': 'vs_5_0', 'compileFlags': 0,
              'variants': rows, 'frozenProductionFilesChanged': False, 'GLExecuted': False,
              'actualAndroidDriver': False, 'actualGame': False,
              'limits': ['These are direct experimental edits to one already-translated HLSL core, not actual ANGLE translations of proposed GLSL and not linked/rasterized programs.',
                         'No numerical, transform-feedback, fallback-byte, Android or physical GPU equivalence follows from successful CPU compilation.',
                         'Static DXBC slots include both branches and may grow while dynamic fallback work shrinks. Reciprocal multiplication can change rounding, subnormal handling and determinant-gate selection.',
                         'No timing, mobile ISA, FPS, heat or battery improvement is measured. Frozen246and all seals remain unchanged.']}
    p = R / 'compiler-feasibility.json'
    assert not p.exists()
    p.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'reportSHA256': sha(p.read_bytes()), 'variants': [{'name': r['variant'], 'slots': r['instructionSlots'], 'temps': r['temporaryRegisters']} for r in rows]}))


if __name__ == '__main__':
    main()
