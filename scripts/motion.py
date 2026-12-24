"""Optional local pixel comparisons. Keep all original files. Never emit an action or OCR text."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
from zlib import crc32

if __package__:
    from .discovery import require
else:
    from discovery import require


def status_band(band, width, height):
    """Ignore only explicitly inspected rows wholly inside the OS status bar."""
    require(band.get('checked') is True and band.get('width') == width and
            band.get('height') == height, '系统状态栏范围未核实或分辨率变化')
    top, bottom = band['top'], band['bottom']
    require(type(top) is type(bottom) is int and 0 <= top < bottom <= height // 16 and
            bottom-top <= height // 32, '仅允许屏幕顶部已核对的狭窄系统状态栏行区间')
    return top, bottom


def describe(raw, band=None, cues=False):
    """The optional status key excludes no app pixels under the caller's checked contract."""
    from PIL import Image
    with Image.open(BytesIO(raw)) as im:
        require(im.format == 'PNG' and im.mode in ('RGB', 'RGBA') and
                not getattr(im, 'is_animated', False), '像素核对须为单幅 RGB/RGBA PNG')
        w, h = im.size
        channels = len(im.mode)
        stride = w * channels
        pixels = memoryview(im.tobytes())
    result = dict(shape=(w, h, channels))
    if band:
        top, bottom = status_band(band, w, h)
        hash_ = sha256(f'{w}/{h}/{channels}/{top}/{bottom}/'.encode('ascii'))
        hash_.update(pixels[:top*stride])
        hash_.update(pixels[bottom*stride:])
        result['surface'] = hash_.hexdigest()
    if cues:
        # Row checksums are hints only. Never use them for cache identity or proof.
        margin = (w // 14) * channels
        rows = [crc32(pixels[i*stride+margin:(i+1)*stride-margin]) for i in range(h)]
        counts = Counter(rows)
        result['rows'] = {row: y for y, row in enumerate(rows)
                          if counts[row] == 1 and h // 20 <= y < h * 19 // 20}
        result['samples'] = pixels[::channels * max(1, w // 63 + 1)].tobytes()
    return result


def difference(before, now):
    if before['shape'] != now['shape']:
        return dict(layout_changed=True)
    a, b = before['samples'], now['samples']
    delta = sum(abs(x-y) > 20 for x, y in zip(a, b))
    out = dict(changed_per_mille=round(1000 * delta / len(a)))
    old, new = before['rows'], now['rows']
    h = now['shape'][1]
    offsets = Counter(y-old[key] for key, y in new.items() if key in old and
                      h / 90 <= abs(y-old[key]) <= h * .9)
    if offsets:
        shift, matches = offsets.most_common(1)[0]
        if matches >= max(8, h // 150):
            out.update(content_dy=shift, matched_rows=matches)
    return out
