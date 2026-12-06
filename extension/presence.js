const COLOR = /^#[0-9a-fA-F]{6}$/;
const quiet = (cue = 'Waiting for activity') => ({state: 'available', color: '#8092ad', cue, stale: true});

export function normalizeFrame(frame, now) {
    if (!frame || frame.schema_version !== 1 || !Number.isFinite(frame.updated_at) ||
        Math.abs(now - frame.updated_at) > 10)
        return quiet('Stale or missing activity');
    return {
        state: frame.state === 'processing' ? 'processing' : 'available',
        color: COLOR.test(frame.color) ? frame.color : '#8092ad',
        cue: frame.state === 'processing' ? (typeof frame.agent === 'string' && frame.agent ? frame.agent.slice(0, 40) + ' · activity observed' : 'Recent activity observed') : 'Waiting for activity',
        stale: false,
    };
}

export function ringVisual(phase, index, active, animate) {
    const wave = animate ? (Math.sin(phase - index * 0.7) + 1) / 2 : 0;
    const activity = active ? 1 : 0.15;
    return {scale: 0.985 + wave * 0.05 * activity, opacity: Math.round(32 + wave * 110 * activity)};
}
