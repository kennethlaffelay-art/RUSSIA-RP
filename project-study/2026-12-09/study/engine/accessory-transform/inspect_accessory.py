"""Pin actual MP accessory mapping and bounded relevant native bodies; no game/RPC execution."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, sys, zipfile
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
WS = OUT.parents[4]
spec = importlib.util.spec_from_file_location('rrp_accessory_registration_base', WS / 'work/project-study-20261209/study/cache/native-hook-orchestration/probe_registration.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
chain = base.chain
MAP = '_Z27GetInternalBoneIDFromSampIDi'
NAMES = (MAP, '_Z26ScrSetPlayerAttachedObjectP13RPCParameters', '_ZN10CPlayerPed12AttachObjectEP20ATTACHED_OBJECT_INFOi', '_ZN10CPlayerPed13ProcessAttachEv', '_ZN10CPlayerPed15SetAttachOffsetEi7CVectorS0_', '_ZN11CPlayerPool22ProcessAttachedObjectsEv', '_ZN10CPlayerPed13GetBoneMatrixEP11RwMatrixTagi', '_Z29GetAnimHierarchyFromSkinClumpP7RpClump', '_Z17RpHAnimIDGetIndexP16RpHAnimHierarchyi', '_Z13ProjectMatrixP7CVectorP7CMatrixS0_', '_Z14RwMatrixRotateP11RwMatrixTagP7CVectorf15RwOpCombineType', '_Z13RwMatrixScaleP11RwMatrixTagP5RwV3d', '_ZN7CObject17SetAttachedObjectEtP7CVectorS1_b', '_ZN7CObject22AttachedToMovingEntityEv')
BONE_NAMES = ('Spine', 'Head', 'Left upper arm', 'Right upper arm', 'Left hand', 'Right hand', 'Left thigh', 'Right thigh', 'Left foot', 'Right foot', 'Right calf', 'Left calf', 'Left forearm', 'Right forearm', 'Left clavicle', 'Right clavicle', 'Neck', 'Jaw')

def sha(data):
    return hashlib.sha256(data).hexdigest()

def main():
    result = {'schema': 'rrp-accessory-native-map-static-v1', 'createdUTC': datetime.now(timezone.utc).isoformat(), 'status': 'passed-pure-valid-ID-mapping', 'AndroidGameNetworkRPCOrBonePoseExecuted': False, 'ABIs': {}}
    with zipfile.ZipFile(WS / 'outputs/RUSSIA-RP-2.4.3.apk') as apk:
        for abi, expected in base.base.base.MPPINS.items():
            data = apk.read('lib/' + abi + '/libmultiplayer.so')
            assert sha(data) == expected
            fixture = base.Fixture(data)
            rows = []
            for samp in range(1, 19):
                case = fixture.call(fixture.e.by_name[MAP]['address'], [samp], 'valid-SAMP-bone-mapping')
                assert not case['events']
                rows.append({'sampBoneID': samp, 'documentedBone': BONE_NAMES[samp - 1], 'actualNativeHAnimTag': case['returnValue']})
            elf, static = chain.base.inventory(data, NAMES)
            for info in static['functions'].values():
                info['codeSHA256'] = sha(elf.bytes(info['address'], info['size']))
                for call in info['calls']:
                    call.pop('precedingInstructions', None)
            destination = OUT / ('native-' + abi + '-v1.json')
            assert not destination.exists()
            destination.write_text(json.dumps({'MPSHA256': expected, 'staticFunctions': static}, indent=2) + '\n', encoding='utf8')
            result['ABIs'][abi] = {'MPSHA256': expected, 'validMappingCases': rows, 'staticReport': {'path': destination.relative_to(WS).as_posix(), 'bytes': destination.stat().st_size, 'sha256': sha(destination.read_bytes())}}
            print(json.dumps({'abi': abi, 'tags': [row['actualNativeHAnimTag'] for row in rows], 'staticBytes': destination.stat().st_size}), flush=True)
    sequences = [[row['actualNativeHAnimTag'] for row in abi['validMappingCases']] for abi in result['ABIs'].values()]
    assert sequences[0] == sequences[1]
    result['findings'] = ['The actual packaged MP maps SAMP bone IDs1..18 to native HAnim tags identically on both ABI. These tags are not dense GPU skin palette indices.', 'Current ProcessAttach uses typed GetAnimHierarchyFromSkinClump and RpHAnimIDGetIndex wrappers, rather than the separately present CPlayerPed::GetBoneMatrix SDK helper.', 'Static body presence alone does not establish a helper active on the attachment path. Actual hierarchy matrices, lifetime and phone attachment alignment remain unknown.']
    result['primaryDocumentation'] = [{'title': 'open.mp Bone IDs', 'url': 'https://open.mp/docs/scripting/resources/boneid', 'accessedUTCDate': '2026-12-09', 'use': 'Names and valid SAMP bone IDs; not native hierarchy node indices.'}, {'title': 'open.mp SetPlayerAttachedObject', 'url': 'https://open.mp/docs/scripting/functions/SetPlayerAttachedObject', 'accessedUTCDate': '2026-12-09', 'use': 'Separate attachment slots0..9 and bone/offset/rotation/scale API parameters.'}]
    result['limits'] = ['Only pure valid mapping helper is CPU-executed here. RPC, player objects, native animation hierarchy, RenderWare transform update and physical gameplay are not executed.', 'Native GetBoneMatrix contains separately observed raw offsets; no claim is made that this SDK helper is called by the active attachment path.', 'Primary open.mp docs are API references, not proof of our server AMX memory-running state or mobile implementation.']
    result['dependencies'] = [{'path': path.relative_to(WS).as_posix(), 'sha256': sha(path.read_bytes())} for path in (Path(__file__), WS / 'work/project-study-20261209/study/cache/native-hook-orchestration/probe_registration.py')]
    destination = OUT / 'mapping-proof-v1.json'
    assert not destination.exists()
    destination.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'bytes': destination.stat().st_size, 'sha256': sha(destination.read_bytes())}), flush=True)

if __name__ == '__main__':
    main()
