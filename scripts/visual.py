"""Short, same-condition evidence cards for a live workspace. No copied input or outcome."""
if __package__:
    from . import discovery as d, motion
else:
    import discovery as d
    import motion


def configure(path):
    if path is None:
        return None
    band = d.read(path)
    d.require(set(band) == {'width', 'height', 'top', 'bottom', 'checked'} and
              all(type(band[k]) is int and band[k] > 0 for k in ('width', 'height')),
              '状态栏配置需包含分辨率、行范围和核对标记')
    motion.status_band(band, band['width'], band['height'])
    return band


def surface(data, raw, checked):
    if not checked:
        return None
    d.require(data.get('status_band'), '本批没有经过核对的状态栏配置')
    return motion.describe(raw, data['status_band'])['surface']


def match(shot, sha, surface_key):
    if shot['sha256'] == sha:
        return 'same_bytes'
    if surface_key and shot.get('surface') == surface_key:
        return 'same_status'
    return None


def fact_source(shot, by_id):
    return by_id[shot['reuse']] if 'reuse' in shot else shot


def card(data, shot):
    by_id = {e['id']: e for e in data['evidence']}
    source = fact_source(shot, by_id)
    facts = source.get('facts')
    if data.get('corrections'):
        if __package__:
            from . import fieldwork
        else:
            import fieldwork
        facts = fieldwork.readings(data).get(source['id'], facts)
    controls = [e['id'] for e in data['entries'] if shot['id'] in e['evidence']
                and e.get('kind') in ('candidate', 'open', 'tab', 'local', 'swipe', 'external')]
    return dict(ref=source['id'], facts=facts, controls=controls[:6], more=len(controls) > 6)


def prepare(data, info, raw, digest, checked, reuse, verify):
    """Call before closing an event. IDs for this visit must be confirmed, never inferred."""
    metadata = {}
    key = surface(data, raw, checked)
    if key:
        metadata['surface'] = key
    if 'facts' in info:
        text = info['facts']
        d.require(not reuse and isinstance(text, str) and 0 < len(text.strip()) <= 240,
                  '只记录当前图的短事实。复用时请引用原卡，不要改写')
        metadata['facts'] = text.strip()
    if not reuse:
        return metadata
    by_id = {e['id']: e for e in data['evidence']}
    d.require(reuse in by_id, '引用的原始画面不在本批')
    requested = by_id[reuse]
    source = fact_source(requested, by_id)
    state = {r['id']: r for r in data['states']}.get(info['state_id'])
    d.require(state and requested['state'] == source['state'] == info['state_id'] and
              state['page'] == info['page_id'], '复用前需重新核对本次页与状态')
    for shot in (requested, source):
        d.require(match(shot, digest, key) and verify(shot), '引用的原图发生变化或业务像素不同')
    d.require(source.get('facts'), '没有可复用的已核事实，请独立登记本帧')
    d.require(source.get('image_reviewer') == info.get('image_reviewer')
              and bool(source.get('human_reviewed')) == bool(info.get('human_reviewed')),
              '核图方式变更，需要重新确认')
    metadata['reuse'] = source['id']
    return metadata


def audit(data):
    previous = {}
    for shot in data['evidence']:
        if shot.get('reuse'):
            source = previous.get(shot['reuse'])
            d.require(source and source.get('facts') and 'facts' not in shot and
                      source['state'] == shot['state'] and
                      source.get('image_reviewer') == shot.get('image_reviewer') and
                      source.get('human_reviewed') == shot.get('human_reviewed') and
                      match(source, shot['sha256'], shot.get('surface')), '复用证据错位或原卡丢失')
        previous[shot['id']] = shot
