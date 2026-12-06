import {normalizeFrame, ringVisual} from './extension/presence.js';
const now = 100;
function check(condition) { if (!condition) throw new Error('assertion failed'); }
const frame = {schema_version: 1, updated_at: 98, state: 'processing', color: '#123456'};
check(normalizeFrame(frame, now).state === 'processing');
check(normalizeFrame(frame, now).cue === 'Recent activity observed');
check(normalizeFrame({...frame, updated_at: 88}, now).stale);
check(normalizeFrame({...frame, updated_at: NaN}, now).stale);
check(normalizeFrame({...frame, color: 'invalid'}, now).color === '#8092ad');
check(normalizeFrame(null, now).stale);
check(ringVisual(0, 0, true, false).opacity === ringVisual(2, 0, true, false).opacity);
check(ringVisual(Math.PI/2, 0, true, true).opacity > ringVisual(Math.PI/2, 0, false, true).opacity);
print('8 presence and animation assertions passed');
