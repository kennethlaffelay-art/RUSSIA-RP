"""Create a concise navigation/qualification matrix from existing study guides.

Only hashes small owned guides. This neither repeats their experiments nor
promotes static/VM evidence to a physical Game qualification.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json
R = Path(__file__).resolve().parent
ROWS = [
 ('server-source', 'Выбранный Pawn мод и серверный lifecycle', 'static-source / configured FTP files',
  'Память запущенного сервера и SQL не исследованы.', ['study/server/RULES.ru.txt']),
 ('server-build', 'Compiler, includes, Linux plugin ABI и воспроизводимость', 'source / ELF / one private offline rebuild',
  'AMX не byte-exact; provenance различия и loaded host plugins не квалифицированы.',
  ['study/server/plugin-abi-review/RUNBOOK.ru.txt', 'study/server/rebuild-reproducibility/REPRODUCIBILITY.ru.txt']),
 ('server-gui', 'Каталог, донат и серверные UI данные', 'static cross-layer comparison',
  'Никакие покупки, баланс или real player records не исполнялись.', ['study/integration/server-ui-review/REVIEW.ru.txt']),
 ('cache-layout', 'HDR2 / TXT / TOC / DAT и ID registry', 'pinned asset metadata / bounded file reads',
  'Установленная папка на физическом телефоне напрямую не проверена.', ['study/cache/RULES.ru.txt']),
 ('cache-install', 'Транзакция установки и восстановление 313 файлов', 'source / DEX / bounded host interruption fixtures',
  'Android lifecycle, реальные permissions и полная установка здесь не выполнялись.', ['study/cache/installer-recovery/GUIDE.ru.txt']),
 ('texture-upload', 'Raster, native upload и RQ consumer', 'finite native CPU / recorded GL boundary',
  'Записанный GL вызов не является результатом GPU или доказательством полного concurrency.', ['study/cache/native-upload-chain/CURRENT.ru.txt']),
 ('texture-caps', 'Capabilities, bank selection и начальный mip', 'static / finite native CPU',
  'Фактические driver caps, выбранные банки и верхний mip телефона неизвестны.',
  ['study/cache/native-caps-discovery/CAPABILITIES.ru.txt', 'study/cache/native-caps-discovery/bank-selection/CURRENT.ru.txt', 'study/cache/native-caps-discovery/mip-policy/CURRENT.ru.txt']),
 ('texture-hook', 'Регистрация wrappers и JNI/dlsym границы', 'static / finite registration recorders',
  'Живые patches и их успех в Android не наблюдались.', ['study/cache/native-hook-orchestration/CURRENT.ru.txt']),
 ('texture-lookup', 'GetEntry, registered order, alias и parent pass', 'finite native CPU with valid synthetic banks',
  'Фактический registry order банков текущей игры не установлен.', ['study/cache/native-hook-orchestration/getentry-lookup/CURRENT.ru.txt']),
 ('texture-owner', 'Texture acquire/release и database baseline', 'finite native CPU / stopped cleanup boundaries',
  'Полный GPU/free lifetime и реальные consumer ownership не доказаны.', ['study/cache/native-texture-ownership/CURRENT.ru.txt']),
 ('sampler', 'MIN/MAG, wrap, mip presence и разные anisotropy policies', 'finite native CPU / GL call recorder / frozen source bindings',
  'Записанные параметры не являются измерением live driver, sampler bindings или context reset.', ['study/cache/sampler-policy/RULES.ru.txt']),
 ('model-data', '94 DFF: геометрия, skin, UV и legacy материалы', 'bounded asset decoding / pinned source comparison',
  'Наличие атрибутов не квалифицирует TBN, PBR или вид конкретного draw.', ['study/engine/model-attributes/GUIDE.ru.txt']),
 ('collision', 'Vehicle / object COL и mapping по registry', 'bounded structural parser / synthetic boundary checks',
  'Duplicate resolution и native принятие legacy файлов неизвестны.', ['study/cache/collision-contract/GUIDE.ru.txt']),
 ('ui-base', 'Package, resources, JNI names и launcher bootstrap', 'Manifest / DEX / bounded native path fixtures',
  'Package, resource namespace и JNI namespace имеют разные контракты.', ['study/ui/RULES.ru.txt', 'study/ui/bootstrap/ENTRYPOINT.ru.txt']),
 ('ui-lifecycle', 'GUI / dialog / inventory lifecycle и resource lookup', 'static / finite DEX fixtures / primary Android source',
  'Native producer thread и actual view attachment остаются отдельными условиями.', ['study/ui/gui-lifecycle/GUIDE.ru.txt', 'study/ui/resource-resolution/GUIDE.ru.txt']),
 ('native-ui', 'Native GUI producer, JNI и snapshot queue ownership', 'static / bounded JNI recorder fixtures',
  'JNI attach не является Android UI dispatch; actual View attachment, GPU snapshot и OS thread identity неизвестны.', ['study/ui/native-ui-thread/GUIDE.ru.txt']),
 ('snapshot-render', 'Inventory snapshots, camera/depth cache и Java bitmap boundary', 'bounded native CPU bookkeeping / DEX / static opcode chain',
  'Синтетический bookkeeping не проверяет реальный raster, Game camera, RGBA orientation или GPU preview.', ['study/ui/snapshot-render/GUIDE.ru.txt']),
 ('wire-encoding', 'CP1251, UTF-8 и JNI Modified UTF-8', 'source / synthetic host byte fixtures',
  'Actual serializer-parser-DB roundtrip конкретного экрана не выполнялся.', ['study/integration/encoding/RULES.ru.txt']),
 ('apk-update', 'Обновление, package slot и публичная подпись APK', 'bounded Manifest / signing block / retained verification receipts',
  'Причина прежнего отказа на телефоне без installer result неизвестна.', ['study/ui/apk-update-contract/GUIDE.ru.txt']),
 ('render-stage', 'CPU stage, очередь и EGL request policy', 'static / pinned current native / DEX',
  'Готовность world framebuffer, actual context, формат framebuffer и FPS не измерены.', ['study/engine/render-stage/RULES.ru.txt', 'study/engine/context-bootstrap/RULES.ru.txt']),
 ('matrix', 'CMatrix ABI и явная affine упаковка', 'finite actual native CPU / independent arithmetic',
  'Камера, normal matrix и lifetime живых объектов отдельно не квалифицированы.', ['study/engine/matrix-layout/RULES.ru.txt']),
 ('skin-palette', '3/4-weight profiles, eligibility и native packing', 'pinned published literals / finite actual native CPU',
  'Условные influence bits закрыты; actual mesh component count, hierarchy, inverse bind и GPU draw неизвестны.', ['study/engine/skin-selector/GUIDE.ru.txt', 'study/engine/palette-caller/GUIDE.ru.txt', 'study/engine/skin-selector/selection-followup/GUIDE.ru.txt']),
 ('accessories', 'Bone ID/tag/index и offset/scale attachments', 'source / finite actual native CPU / stopped world boundary',
  'Полная rotation, actual bone poses и отображение на телефоне не проверены.', ['study/engine/accessory-transform/RULES.ru.txt']),
 ('normals', 'Освещение при nonuniform scale / shear / reflection', 'pinned profile expressions / conditional CPU geometry',
  'Математический пример не доказывает текущий визуальный баг; существующий optional adapter описан отдельно.', ['study/engine/normal-contract/GUIDE.ru.txt', 'study/engine/normal-contract/adapter-followup/GUIDE.ru.txt']),
 ('shader-budget', 'RQMaxBones, matcher и объявленные uniform budgets', 'sealed native scalar formula reused / static source arithmetic',
  'Declared rows и синтаксический matcher не квалифицируют actual linked program или новый skeleton.', ['study/engine/shader-budget/GUIDE.ru.txt']),
 ('resource-lifecycle', 'Владение material clones, shadow maps и context lifetime', 'frozen source review / primary Android and EGL references',
  'Manager epoch не равен EGL generation; postfx Session имеет отдельную context policy, live recovery не проверена.', ['study/engine/resource-lifecycle/GUIDE.ru.txt', 'study/engine/color-space/GUIDE.ru.txt']),
 ('native-file-map', 'PT_LOAD, section inventory и точные code/data адреса', 'current ELF metadata / bounded file-byte consistency checks',
  'PF_X gaps не объявлены кодом; .text scan не устанавливает полный live call graph.', ['study/engine/native-file-mapping/GUIDE.ru.txt']),
 ('color-space', 'LDR capture, linear processing, half-float precision и output encoding', 'current renderer member/source binding / primary extension references',
  'Source recipe не устанавливает actual surface/copy semantics, Game activation или scene HDR.', ['study/engine/color-space/GUIDE.ru.txt']),
 ('alpha-contract', 'Material alpha, cutout thresholds, codecs и fragment variants', 'pinned asset metadata / finite native CPU / GL call recorder',
  'Фактические blend/depth flags, selected fragment variant, GlobalColor, sorting и GPU appearance неизвестны.', ['study/engine/alpha-contract/GUIDE.ru.txt']),
 ('world-environment', 'World/player time, weather cache, sky resources и timecycle', 'static exact Pawn/native / independent valid-input arithmetic',
  'Configured files не равны running AMX; RPC delivery, symbol binding, active sky и frame interpolation не наблюдались.', ['study/integration/world-environment/GUIDE.ru.txt']),
 ('budgets', 'Логический объём mip payload и бюджет текстур', 'pinned headers / payload arithmetic',
  'Это не измерение VRAM, residency, RSS, bandwidth или FPS.', ['study/engine/texture-budget/RULES.ru.txt']),
 ('engine-port', 'Отдельный reVC и карта перехода с SA/CRMP', 'bounded primary-source compatibility review',
  'Полная замена сетевого ядра текущего APK на reVC не установлена.', ['study/engine/revc-compatibility/RULES.ru.txt']),
]

def main():
    rows = []
    for key, title, evidence, remaining, guides in ROWS:
        refs = []
        for name in guides:
            p = R / name
            data = p.read_bytes()
            assert len(data) < 100000
            refs.append({'path': name, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
        rows.append({'id': key, 'title': title, 'evidenceLevel': evidence,
                     'remainingBoundary': remaining, 'guides': refs})
    status = json.loads((R / 'status.json').read_text('utf8'))
    unfinished = ['study/engine/frame-scheduling', 'study/engine/depth-cull-contract',
                  'study/integration/headlight-contract', 'study/cache/vehicle-frames']
    closed = status['state'] == 'closed_after_deadline'
    result = {'schema': 'rrp-study-contract-navigation-v1',
        'createdUTC': datetime.now(timezone.utc).isoformat(),
        'baseline': 'APK2.4.3 / cache23 / configured FTP files observation 2026-12-09',
        'physicalGameQualified': False, 'rows': rows,
        'inProgressSeparateScopes': [] if closed else unfinished,
        'unfinishedScopesPreserved': unfinished if closed else [],
        'researchClosed': closed}
    (R / 'CONTRACTS.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    text = ['Карта проверенных контрактов RUSSIA RP', '',
            'Читать вместе с WORKFLOW.ru.txt. Каждый пункт ведёт к точному guide.',
            'Указанный уровень доказательств ограничен своим слоем; physical Game здесь не квалифицирован.', '']
    for row in rows:
        text.extend([row['title'], 'Уровень: ' + row['evidenceLevel'],
                     'Граница: ' + row['remainingBoundary'],
                     *['  ' + r['path'] for r in row['guides']], ''])
    text.extend(['Незавершённые участки сохранены; работа остановлена по сроку:' if closed else 'Новые отдельные участки ещё в работе:',
                 *(result['unfinishedScopesPreserved'] if closed else result['inProgressSeparateScopes']), ''])
    (R / 'CONTRACTS.ru.txt').write_text('\n'.join(text), encoding='utf8')
    print(json.dumps({'contractRows': len(rows), 'guideRefs': sum(len(r['guides']) for r in rows)}))

if __name__ == '__main__':
    main()
