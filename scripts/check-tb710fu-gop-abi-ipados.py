#!/usr/bin/env python3
"""Structural validation for the 24A446 IOMobileFramebufferLegacy ABI fixture.

The fixture itself is extracted from the Apple 24A446 kernelcache; this check
validates its internal structure before TB710FU's GopFramebuffer source is
rewritten against it. It does not assert the macOS 26C5035r family ABI.
"""


def require(value, message):
    if not value:
        raise SystemExit(message)


def check_fixture(fixture):
    slots = [(int(t, 16), int(d, 16)) for t, d in fixture['slots']]
    require(len(slots) > 0, 'empty legacy vtable')
    require(all(target and diversity for target, diversity in slots),
            'legacy vtable has a zero target or diversity')
    instance = int(fixture['instance_size'], 16)
    require(instance > 0, 'invalid legacy instance size')
    require(int(fixture['collection_slide'], 16) > 0, 'invalid collection slide')
    require(int(fixture['vtable'], 16) > 0, 'invalid vtable address')
    methods = fixture.get('methods', {})
    require(all(0 <= slot < len(slots) for slot in methods.values()),
            'named method slot outside legacy vtable')
    display, request = fixture['display'], fixture['request']
    require(all(isinstance(display[k], int) and display[k] >= 0 for k in display),
            'invalid display field offsets')
    require(all(isinstance(request[k], int) and request[k] >= 0 for k in request),
            'invalid request field offsets')
    bindings = fixture.get('bindings', {})
    require(bindings and all(int(v, 16) for v in bindings.values()),
            'invalid original bindings')
    return {
        'instance_size': hex(instance),
        'slot_count': len(slots),
        'base_slots': fixture.get('base_slots', 168),
        'kernelcache_sha256': fixture['kernelcache_sha256'],
    }
