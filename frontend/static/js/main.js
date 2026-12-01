// RS24: one script for every page. The body id picks which page to set up.

const LOW_TIRE = 15;                // percent: warn and pause auto-play at or below this
const LOW_FUEL = 10;                // percent
const AUTO_PLAY_DELAY_MS = 350;     // pause between laps while auto-play runs
const PROFILE_IMAGES = Array.from({ length: 14 }, (_, i) => `profile${i + 1}.png`);     // 13 and 14: Apple's 🏎️, for the two saved players
const DEFAULT_LAP_TIME = 30.5;     // seconds, used on the map before any lap has run
const MAP_MIN_SPACING = 0.018;     // share of a lap: keeps close cars from hiding each other on the map
const MAP_GRID_SPACING = 0.009;    // share of a lap between grid slots before the start, two by two
const DRIVE_AFTER_LAP_MS = 1500;   // how long the cars drive on after a lap is run before stopping

// Whether the race is running, for everything that drives with it. On the dashboard the cars
// on the map and in the backdrop drive while laps are being run and glide to a stop when they
// aren't: they wait on the grid before the start and stand still while the race is paused.
// On the other pages the backdrop just cruises.
const raceMotion = {
    synced: false,
    until: 0,                       // performance.now() time the cars drive until
    drive(ms) { this.until = Math.max(this.until, performance.now() + ms); },
    halt() { this.until = 0; },
    driving(now) { return !this.synced || now < this.until; }
};

// Weather icons for the track widget, drawn inline so there is nothing to download
const SUN = '<circle cx="12" cy="12" r="4.5" fill="#FFD60A"/><path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8" stroke="#FFD60A" stroke-width="1.8" stroke-linecap="round"/>';
const CLOUD = '<path d="M7.5 19h9.5a4 4 0 0 0 .6-7.95A5.5 5.5 0 0 0 7 10.2 4.4 4.4 0 0 0 7.5 19z" fill="#fff"/>';
const UP = svg => `<g transform="translate(0 -3)">${svg}</g>`;          // the cloud raised for what falls from it
const BOLT = '<path d="M13 13.2 9.6 18.6h2.9l-1.4 4.2 4.6-6h-2.9l1.7-3.6z" fill="#FFD60A"/>';
const SNOWFLAKE = '<path d="M12 2.8v18.4M4 7.4l16 9.2M4 16.6l16-9.2M12 2.8l-2 2M12 2.8l2 2M12 21.2l-2-2M12 21.2l2-2" stroke="#fff" stroke-width="1.7" stroke-linecap="round" fill="none"/>';

// Every kind of weather: its icon, and how it looks.
//   grey:   washes the sky and photo out (negative: more vivid)    dark:  darkens the day
//   clouds: how much of the sky is cloud, 0 to 1                    fx:    what falls or blows (createWeatherFX)
//   haze:   fog or dust over everything, 0 to 1, in hazeColor       tint:  a color laid over the photo
// Each condition's SF Symbol, by day and at night
const WEATHER_SYMBOLS = {
    'Sunny': ['sun.max', 'moon.stars'], 'Partly Cloudy': ['cloud.sun', 'cloud.moon'], 'Cloudy': ['cloud', 'cloud'],
    'Rain': ['cloud.rain', 'cloud.rain'], 'Downpour': ['cloud.heavyrain', 'cloud.heavyrain'],
    'Thunderstorm': ['cloud.bolt.rain', 'cloud.bolt.rain'], 'Typhoon': ['hurricane', 'hurricane'], 'Hail': ['cloud.hail', 'cloud.hail'],
    'Fog': ['cloud.fog', 'cloud.fog'], 'Snow': ['cloud.snow', 'cloud.snow'], 'Blizzard': ['wind.snow', 'wind.snow'],
    'Sandstorm': ['sun.dust', 'sun.dust'], 'Heatwave': ['sun.max', 'moon.stars']
};
const weatherSymbol = (condition, night = false) => (WEATHER_SYMBOLS[condition] || WEATHER_SYMBOLS.Sunny)[night ? 1 : 0];

const WEATHER = {
    'Sunny':         { icon: SUN },
    'Partly Cloudy': { icon: '<g transform="translate(-3 -4) scale(.85)">' + SUN + '</g>' + CLOUD, grey: 0.12, clouds: 0.35 },
    'Cloudy':        { icon: CLOUD, grey: 0.45, clouds: 0.85, dark: 0.15 },
    'Rain':          { icon: UP(CLOUD) + '<path d="M9 19l-1 2.5M13 19l-1 2.5M17 19l-1 2.5" stroke="#64D2FF" stroke-width="1.8" stroke-linecap="round"/>',
                       grey: 0.6, clouds: 0.95, dark: 0.3, fx: 'rain' },
    'Downpour':      { icon: UP(CLOUD) + '<path d="M7.5 18l-1.6 4.4M11 18l-1.6 4.4M14.5 18l-1.6 4.4M18 18l-1.6 4.4" stroke="#64D2FF" stroke-width="1.9" stroke-linecap="round"/>',
                       grey: 0.72, clouds: 1, dark: 0.5, fx: 'downpour', haze: 0.12 },
    'Thunderstorm':  { icon: UP(CLOUD) + BOLT, grey: 0.72, clouds: 1, dark: 0.6, fx: 'storm' },
    'Typhoon':       { icon: '<circle cx="12" cy="12" r="2.6" fill="none" stroke="#9FD3FF" stroke-width="2"/><path d="M12 3.4c-4.6 0-8.1 3-8.6 7.2 2-2.7 4.7-3.8 8.6-3.8M12 20.6c4.6 0 8.1-3 8.6-7.2-2 2.7-4.7 3.8-8.6 3.8" stroke="#9FD3FF" stroke-width="2" fill="none" stroke-linecap="round"/>',
                       grey: 0.8, clouds: 1, dark: 0.7, fx: 'typhoon', haze: 0.2 },
    'Hail':          { icon: UP(CLOUD) + '<circle cx="8.5" cy="19.6" r="1.4" fill="#fff"/><circle cx="12.5" cy="21.4" r="1.4" fill="#fff"/><circle cx="16.5" cy="19.6" r="1.4" fill="#fff"/>',
                       grey: 0.6, clouds: 1, dark: 0.45, fx: 'hail' },
    'Fog':           { icon: '<g transform="translate(2 -4) scale(.8)">' + CLOUD + '</g><path d="M3.5 15h17M5.5 18.5h13M3.5 22h17" stroke="#E5E5EA" stroke-width="1.8" stroke-linecap="round"/>',
                       grey: 0.55, clouds: 0.5, dark: 0.15, fx: 'fog', haze: 0.5 },
    'Snow':          { icon: UP(CLOUD) + '<path d="M8 18.4v3.2M6.4 20h3.2M16 18.4v3.2M14.4 20h3.2M12 19.6v3.2M10.4 21.2h3.2" stroke="#fff" stroke-width="1.4" stroke-linecap="round"/>',
                       grey: 0.5, clouds: 0.95, dark: 0.1, fx: 'snow', haze: 0.18, tint: '#dbe9ff', tintOpacity: 0.35 },
    'Blizzard':      { icon: '<g transform="translate(-2 -1) scale(.8)">' + SNOWFLAKE + '</g><path d="M12 17h7a2.2 2.2 0 1 0-2.2-2.2M10 21h6.5a2 2 0 1 1-2 2" stroke="#9FD3FF" stroke-width="1.7" fill="none" stroke-linecap="round"/>',
                       grey: 0.65, clouds: 1, dark: 0.2, fx: 'blizzard', haze: 0.45, tint: '#e6efff', tintOpacity: 0.4 },
    'Sandstorm':     { icon: '<path d="M3 8h11a3 3 0 1 0-3-3M3 13h16a3 3 0 1 1-3 3M3 18h8" stroke="#E8B57A" stroke-width="1.9" stroke-linecap="round" fill="none"/>',
                       grey: 0.25, clouds: 0, dark: 0.2, fx: 'sand', haze: 0.45, hazeColor: [214, 150, 84], tint: '#d9893a', tintOpacity: 0.55 },
    'Heatwave':      { icon: '<circle cx="12" cy="8.5" r="4" fill="#FF9F0A"/><path d="M12 1.5v1.6M4.4 8.5H2.8M21.2 8.5h-1.6M6.5 3.2l1.1 1.1M17.5 3.2l-1.1 1.1" stroke="#FF9F0A" stroke-width="1.7" stroke-linecap="round"/><path d="M4 16c1.6-1.3 2.6 1.3 4.2 0s2.6 1.3 4.2 0 2.6 1.3 4.2 0 2.6 1.3 3.4.4M4 20.4c1.6-1.3 2.6 1.3 4.2 0s2.6 1.3 4.2 0 2.6 1.3 4.2 0" stroke="#FF453A" stroke-width="1.6" fill="none" stroke-linecap="round"/>',
                       grey: -0.2, clouds: 0, fx: 'heat', haze: 0.12, hazeColor: [255, 170, 90], tint: '#ff7a2f', tintOpacity: 0.32 }
};
const lookOf = condition => WEATHER[condition] || WEATHER['Sunny'];

// Puts a new look on without its transitions (for the first look after a page loads):
// transitions are off until the next two frames have drawn
function settle(element) {
    element.classList.add('is-settling');
    requestAnimationFrame(() => requestAnimationFrame(() => element.classList.remove('is-settling')));
}

// ---------------------------------------------------------------------------
// Time of day: the sky's colors through the day (top and bottom), how much
// daylight there is, and the phase names. Shared by the dashboard, the weather
// widget, and the backdrop.
// ---------------------------------------------------------------------------

const SKY = [   // hour, sky top, sky bottom
    [0, '#070b1d', '#1b2340'], [5, '#0d1430', '#2b3553'], [6, '#3d3b6e', '#f4a582'],
    [7, '#4a78c8', '#ffd6a5'], [9, '#2f80ed', '#9fd3f7'], [13, '#2b74d9', '#8ccaf3'],
    [16.5, '#3567c4', '#a8c9e8'], [18, '#5b5ea6', '#f7b267'], [19.2, '#3b2c5e', '#f4845f'],
    [20.2, '#1c1d3f', '#7a3e65'], [21.2, '#0a0f24', '#1d2445'], [24, '#070b1d', '#1b2340']
];
const hexToRgb = hex => [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16));
const mix = (from, to, amount) => from.map((value, i) => Math.round(value + (to[i] - value) * amount));
const rgb = color => `rgb(${color.join(',')})`;

function skyAt(hour) {
    const next = SKY.findIndex(([h]) => h > hour);
    const [h0, top0, bottom0] = SKY[next - 1];
    const [h1, top1, bottom1] = SKY[next];
    const t = (hour - h0) / (h1 - h0);
    return [mix(hexToRgb(top0), hexToRgb(top1), t), mix(hexToRgb(bottom0), hexToRgb(bottom1), t)];
}

// 0 at night, 1 in full daylight
function daylight(hour) {
    if (hour < 5 || hour >= 21) return 0;
    if (hour < 7.5) return (hour - 5) / 2.5;
    if (hour < 17) return 1;
    return 1 - (hour - 17) / 4;
}

function phaseOf(hour) {
    if (hour < 5 || hour >= 21) return 'Night';
    if (hour < 7.5) return 'Dawn';
    if (hour < 17) return 'Day';
    if (hour < 20) return 'Sunset';
    return 'Dusk';
}

// The sky for an hour and a kind of weather: washed grey under cloud, darker in a storm
function skyFor(hour, condition) {
    const look = lookOf(condition);
    const light = daylight(hour);
    const grey = Math.max(0, look.grey || 0) * (0.4 + 0.6 * light);
    const dark = (look.dark || 0) * light * 0.55;
    const [top, bottom] = skyAt(hour).map(color => mix(mix(color, [107, 119, 133], grey), [14, 18, 28], dark));
    return { top, bottom, light };
}

// Buttons brighten where the pointer is
document.addEventListener('pointermove', event => {
    const button = event.target.closest && event.target.closest('.btn');
    if (button) {
        const box = button.getBoundingClientRect();
        button.style.setProperty('--mx', `${event.clientX - box.left}px`);
        button.style.setProperty('--my', `${event.clientY - box.top}px`);
    }
}, { passive: true });

let backdrop = null;

document.addEventListener('DOMContentLoaded', () => {
    backdrop = createCircuitBackdrop();
    const pages = {
        'setup-page': initializeSetupPage,
        'home-page': initializeHomePage,
        'end-page': initializeEndPage
    };
    const init = pages[document.body.id];
    if (init) {
        init();
    }
});

// ---------------------------------------------------------------------------
// Backdrop: the circuit seen from a drone. The track lies huge on the ground in
// perspective while the camera slowly circles it, and every car paints a trail
// of light round it: white headlights when it's coming toward you, red tail
// lights going away, your two cars in their own colors. On the dashboard the
// trails are the real race, in order with the real gaps; they speed up during
// auto-play and slow under yellow. The glass windows blur it into moving light.
// Above it, the sky at the track's time of day, like the Apple Weather app:
// blue with drifting clouds by day, golden at sunset, stars and the moon at
// night, and the weather falling or blowing across all of it. By night it's a
// long exposure under floodlights; by day the trails shrink to motion blur.
// ---------------------------------------------------------------------------

function createCircuitBackdrop() {
    const canvas = document.getElementById('circuit');
    const outline = document.getElementById('circuit-outline');
    const holder = document.querySelector('.backdrop');
    if (!canvas || !outline) {
        return { setTrack() {}, setField() {}, setPace() {}, toGrid() {}, setScene() {} };
    }
    const ctx = canvas.getContext('2d');
    const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const SAMPLES = 360;            // points measured along the outline
    const LAP_SECONDS = 24;         // a cruising lap
    const ORBIT_SECONDS = 360;      // one turn of the camera round the circuit
    const TILT = 63 * Math.PI / 180;
    const TRAIL = 0.17;             // how much of a lap each trail of light covers
    const PLAYER_COLORS = { 1: [255, 69, 58], 2: [10, 132, 255] };
    const HEADLIGHT = [255, 244, 228];
    const TAILLIGHT = [255, 52, 40];

    let width = 0, height = 0, ratio = 1, depth = 1000;
    let track = null;               // the circuit being shown
    let waiting = null;             // the next one, once this one has faded out
    let shown = 0;                  // how faded in the scene is, 0..1
    let field = new Map();          // car -> { behind, target, slot }: laps behind the leader
    let pace = 1;
    let go = 1;                     // 0 stopped to 1 driving, easing with raceMotion
    let phase = 0;                  // laps the field has cruised
    let orbit = Math.random() * Math.PI * 2;
    let dirty = true;
    let last = performance.now();

    // The time of day and the weather (setScene)
    let sceneSet = false;
    let light = 0;                  // 0 at night, 1 in full daylight
    let look = lookOf('Sunny');
    let skyBottom = [27, 35, 64];
    let skyTop = [7, 11, 29];
    let sunLight = 0;               // the daylight there would be without an eclipse (where the sun stands)
    // The rare things in the sky (setScene's third argument): how much of each is wanted, 0..1,
    // and how much is showing, easing toward it
    let wondersWanted = {};
    const wonders = {};
    let meteors = [];
    let skyClock = 0;
    const weatherFx = createWeatherFX(document.getElementById('weather'), { bolts: true });
    const stars = Array.from({ length: 110 }, () => ({
        x: Math.random(), y: Math.random() * 0.42, r: 0.4 + Math.random() * 0.9, phase: Math.random() * 6.3
    }));
    let clouds = [];                // each with alpha, easing to target (0 when it's leaving)
    let cloudSprites = [];
    let oldSprites = null;          // the clouds' last colors, fading out
    let spriteBlend = 1;
    let cloudKey = '';

    // Until there's a race: a made-up field with your two cars in it
    for (let i = 0; i < 16; i++) {
        const behind = i * 0.05 + Math.random() * 0.02;
        field.set(i, { behind, target: behind, slot: i === 3 ? 1 : i === 8 ? 2 : 0 });
    }

    function build(spec) {
        outline.setAttribute('d', spec.outline);
        const length = outline.getTotalLength();
        const points = [];
        for (let i = 0; i < SAMPLES; i++) {
            const point = outline.getPointAtLength(length * i / SAMPLES);
            points.push([point.x, point.y]);
        }
        const normals = points.map((_, i) => {
            const [x0, y0] = points[(i - 1 + SAMPLES) % SAMPLES];
            const [x1, y1] = points[(i + 1) % SAMPLES];
            const size = Math.hypot(x1 - x0, y1 - y0) || 1;
            return [-(y1 - y0) / size, (x1 - x0) / size];
        });
        const xs = points.map(p => p[0]);
        const ys = points.map(p => p[1]);
        const box = { x: Math.min(...xs), y: Math.min(...ys), w: Math.max(...xs) - Math.min(...xs), h: Math.max(...ys) - Math.min(...ys) };
        box.cx = box.x + box.w / 2;
        box.cy = box.y + box.h / 2;
        box.size = Math.max(box.w, box.h);
        let start = 0;
        let best = Infinity;
        const [sx, sy] = spec.start || points[0];
        points.forEach(([x, y], i) => {
            const distance = (x - sx) ** 2 + (y - sy) ** 2;
            if (distance < best) {
                best = distance;
                start = i / SAMPLES;
            }
        });
        return { outline: spec.outline, points, normals, box, start, travel: spec.direction === 'with' ? -1 : 1 };
    }

    // A point on the outline, by share of the way round; side moves it across the track
    function at(share, side = 0) {
        const t = (((share % 1) + 1) % 1) * SAMPLES;
        const i = Math.floor(t) % SAMPLES;
        const j = (i + 1) % SAMPLES;
        const f = t - Math.floor(t);
        const a = track.points[i], b = track.points[j];
        const n = track.normals[i];
        return [a[0] + (b[0] - a[0]) * f + n[0] * side, a[1] + (b[1] - a[1]) * f + n[1] * side];
    }

    // Where a car is when it's this many laps past the start/finish line
    const onTrack = (laps, side = 0) => at(track.start - track.travel * laps, side);

    function projector(camera) {
        const cos = Math.cos(camera.angle), sin = Math.sin(camera.angle);
        const lean = Math.sin(TILT), rise = Math.cos(TILT);
        return (x, y) => {
            const dx = (x - camera.cx) * camera.scale;
            const dy = (y - camera.cy) * camera.scale;
            const across = dx * cos - dy * sin;
            const ahead = -(dx * sin + dy * cos);
            const z = depth + ahead * lean;
            const shrink = depth / z;
            return [camera.ax + across * shrink, camera.ay - ahead * rise * shrink, z, shrink];
        };
    }

    function resize() {
        ratio = Math.min(window.devicePixelRatio || 1, 1.25);
        width = window.innerWidth;
        height = window.innerHeight;
        canvas.width = Math.round(width * ratio);
        canvas.height = Math.round(height * ratio);
        depth = Math.max(width, height) * 1.05;
        dirty = true;
    }

    // Strokes a closed loop of projected points, narrowing with distance
    function strokeLoop(projected, near, widthAtFocus, style) {
        const groups = new Map();
        for (let i = 0; i < projected.length; i++) {
            const a = projected[i];
            const b = projected[(i + 1) % projected.length];
            if (a[2] < near || b[2] < near) {
                continue;
            }
            const group = Math.round(Math.log((a[3] + b[3]) / 2) / Math.log(1.2));
            if (!groups.has(group)) {
                groups.set(group, []);
            }
            groups.get(group).push(a, b);
        }
        ctx.strokeStyle = style;
        groups.forEach((segments, group) => {
            ctx.lineWidth = Math.max(0.5, widthAtFocus * 1.2 ** group);
            ctx.beginPath();
            let lastPoint = null;
            for (let k = 0; k < segments.length; k += 2) {
                if (segments[k] !== lastPoint) {
                    ctx.moveTo(segments[k][0], segments[k][1]);
                }
                ctx.lineTo(segments[k + 1][0], segments[k + 1][1]);
                lastPoint = segments[k + 1];
            }
            ctx.stroke();
        });
    }

    const rgba = (color, alpha) => `rgba(${color[0]}, ${color[1]}, ${color[2]}, ${alpha})`;

    function draw(time) {
        ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
        ctx.clearRect(0, 0, width, height);
        if (!track || shown <= 0) {
            return;
        }
        const box = track.box;
        const camera = {
            cx: box.cx, cy: box.cy, angle: orbit,
            scale: Math.max(width, height * 1.5) * 0.98 / box.size,
            ax: width / 2, ay: height * 0.64
        };
        const project = projector(camera);
        const near = depth * 0.15;
        const unit = 1 / camera.scale;          // one pixel at the middle, in map units
        ctx.lineCap = 'round';
        ctx.lineJoin = 'round';

        // The ground: a grid fixed to the circuit, so it turns with the camera
        const step = box.size / 9;
        const reach = box.size * 2.2;
        ctx.beginPath();
        for (let offset = -reach; offset <= reach; offset += step) {
            for (const [x0, y0, x1, y1] of [
                [box.cx + offset, box.cy - reach, box.cx + offset, box.cy + reach],
                [box.cx - reach, box.cy + offset, box.cx + reach, box.cy + offset]
            ]) {
                let a = project(x0, y0);
                let b = project(x1, y1);
                if (a[2] < near && b[2] < near) {
                    continue;
                }
                if (a[2] < near || b[2] < near) {
                    const t = (near - a[2]) / (b[2] - a[2]);
                    const cut = project(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t);
                    if (a[2] < near) a = cut; else b = cut;
                }
                ctx.moveTo(a[0], a[1]);
                ctx.lineTo(b[0], b[1]);
            }
        }
        ctx.strokeStyle = rgba(mix([170, 190, 255], [255, 255, 255], light), 0.045 + 0.05 * light);
        ctx.lineWidth = 1;
        ctx.stroke();

        // The track: asphalt (faintly lit at night, dark by day) with white edges
        const half = 13 * unit;
        const middle = track.points.map(([x, y]) => project(x, y));
        const edges = [-1, 1].map(side => track.points.map(([x, y], i) =>
            project(x + track.normals[i][0] * half * side, y + track.normals[i][1] * half * side)));
        strokeLoop(middle, near, 26, rgba(mix([255, 255, 255], [8, 10, 16], light), 0.05 + 0.3 * light));
        edges.forEach(edge => strokeLoop(edge, near, 1.3, `rgba(255, 255, 255, ${0.2 + 0.25 * light})`));

        ctx.globalCompositeOperation = 'lighter';

        // Floodlights round the outside of the track, twinkling a little; off in daylight
        const floodlights = 1 - 0.9 * light;
        for (let i = 0; i < SAMPLES && floodlights > 0.05; i += 9) {
            const side = (i / 9) % 2 ? 2.1 : -2.1;
            const [x, y] = [track.points[i][0] + track.normals[i][0] * half * side, track.points[i][1] + track.normals[i][1] * half * side];
            const [px, py, z, shrink] = project(x, y);
            if (z < near) {
                continue;
            }
            const glow = (0.55 + 0.45 * Math.sin(time * 1.3 + i * 1.7)) * floodlights;
            ctx.fillStyle = `rgba(255, 220, 170, ${0.1 * glow})`;
            ctx.beginPath();
            ctx.arc(px, py, 11 * shrink, 0, Math.PI * 2);
            ctx.fill();
            ctx.fillStyle = `rgba(255, 240, 214, ${0.9 * glow})`;
            ctx.beginPath();
            ctx.arc(px, py, 1.8 * shrink, 0, Math.PI * 2);
            ctx.fill();
        }

        // Trails of light, players last so they sit on top. A long exposure at night;
        // in daylight they shrink to a short blur behind each car, and to just its lights when it stops.
        const trail = TRAIL * (1 - 0.72 * light) * (0.05 + 0.95 * (still ? 1 : go));
        const bloom = 1 - 0.55 * light;
        const cars = [...field.values()].sort((a, b) => (a.slot ? 1 : 0) - (b.slot ? 1 : 0));
        cars.forEach((car, index) => {
            const head = phase - car.behind;
            const lane = ((index * 7) % 5 - 2) * half * 0.28;     // cars spread across the track a little
            const points = [];
            for (let k = 0; k <= 40; k++) {
                const [x, y] = onTrack(head - trail * (1 - k / 40), lane);
                const projected = project(x, y);
                if (projected[2] < near) {
                    return;
                }
                points.push(projected);
            }
            const tail = points[0];
            const tip = points[points.length - 1];
            // Coming toward the camera: headlights; going away: tail lights
            const toward = (tail[2] - tip[2]) / (Math.abs(tail[2] - tip[2]) + depth * 0.01);
            const color = car.slot ? PLAYER_COLORS[car.slot]
                : HEADLIGHT.map((value, c) => Math.round(TAILLIGHT[c] + (value - TAILLIGHT[c]) * (toward * 0.5 + 0.5)));
            const path = () => {
                ctx.beginPath();
                points.forEach(([x, y], k) => (k ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
            };
            // Bloom: a wide soft glow, a medium glow, and a hot core
            const passes = car.slot ? [[44, 0.07], [13, 0.26], [3.8, 1]] : [[30, 0.05], [9, 0.2], [2.6, 1]];
            for (const [widthAtFocus, alpha] of passes) {
                const gradient = ctx.createLinearGradient(tail[0], tail[1], tip[0], tip[1]);
                gradient.addColorStop(0, rgba(color, 0));
                gradient.addColorStop(1, rgba(color, (alpha < 1 ? alpha * bloom : alpha) * shown));
                ctx.strokeStyle = gradient;
                ctx.lineWidth = widthAtFocus * tip[3];
                path();
                ctx.stroke();
            }
            ctx.fillStyle = rgba(color, 0.22 * shown);
            ctx.beginPath();
            ctx.arc(tip[0], tip[1], (car.slot ? 12 : 7) * tip[3], 0, Math.PI * 2);
            ctx.fill();
            ctx.fillStyle = `rgba(255, 255, 255, ${0.9 * shown})`;
            ctx.beginPath();
            ctx.arc(tip[0], tip[1], (car.slot ? 2.6 : 1.6) * tip[3], 0, Math.PI * 2);
            ctx.fill();
        });

        // Fade toward the horizon (sooner in fog and dust), and the whole scene in and out
        // between tracks
        const haze = look.haze || 0;
        ctx.globalCompositeOperation = 'destination-in';
        const fade = ctx.createLinearGradient(0, 0, 0, height);
        fade.addColorStop(0, 'rgba(0, 0, 0, 0)');
        fade.addColorStop(0.12 + haze * 0.25, 'rgba(0, 0, 0, 0)');
        fade.addColorStop(0.48 + haze * 0.3, `rgba(0, 0, 0, ${shown})`);
        fade.addColorStop(1, `rgba(0, 0, 0, ${shown})`);
        ctx.fillStyle = fade;
        ctx.fillRect(0, 0, width, height);
        ctx.globalCompositeOperation = 'source-over';
    }

    // ---- The sky ----

    // A soft cumulus for the sky: round puffs over a flat base, lit on top, shaded below
    function cloudSprite(top, bottom, seed) {
        const sprite = document.createElement('canvas');
        sprite.width = 520;
        sprite.height = 220;
        const c = sprite.getContext('2d');
        // A fixed shape for each of the four clouds, so recoloring them for the light doesn't change them
        let state = seed * 9301 + 49297;
        const random = () => (state = (state * 9301 + 49297) % 233280) / 233280;
        const puffs = 9 + Math.floor(random() * 5);
        for (let i = 0; i < puffs; i++) {
            const x = 90 + random() * 340;
            const r = 38 + random() * 52 * (1 - Math.abs(x - 260) / 320);
            const y = 160 - r * (0.55 + random() * 0.4);
            const puff = c.createRadialGradient(x, y, 0, x, y, r);
            puff.addColorStop(0, 'rgba(255, 255, 255, 1)');
            puff.addColorStop(0.6, 'rgba(255, 255, 255, 0.85)');
            puff.addColorStop(1, 'rgba(255, 255, 255, 0)');
            c.fillStyle = puff;
            c.beginPath();
            c.arc(x, y, r, 0, Math.PI * 2);
            c.fill();
        }
        c.globalCompositeOperation = 'source-in';
        const shade = c.createLinearGradient(0, 40, 0, 180);
        shade.addColorStop(0, rgb(top));
        shade.addColorStop(1, rgb(bottom));
        c.fillStyle = shade;
        c.fillRect(0, 0, sprite.width, sprite.height);
        return sprite;
    }

    // Clouds: white by day, grey and heavy in a storm, dark and moonlit at night
    function cloudColors() {
        const dark = look.dark || 0;
        const dayTop = mix([255, 255, 255], [150, 158, 172], dark);
        const dayBottom = mix([206, 215, 229], [86, 92, 106], dark);
        const top = mix([62, 70, 90], dayTop, light);
        const bottom = mix(mix([28, 33, 46], dayBottom, light), skyBottom, 0.2);
        return [top, bottom];
    }

    function setClouds() {
        const [top, bottom] = cloudColors();
        const key = `${top}|${bottom}|${look.clouds || 0}`;
        if (key === cloudKey) {
            return;
        }
        cloudKey = key;
        // New colors fade over the old ones
        oldSprites = cloudSprites.length ? cloudSprites : null;
        spriteBlend = oldSprites ? 0 : 1;
        cloudSprites = Array.from({ length: 4 }, (_, i) => cloudSprite(top, bottom, i + 1));
        // More cloud fades in where the sky is filling up; less fades out
        const count = Math.round((look.clouds || 0) * 11);
        const staying = clouds.filter(cloud => cloud.target > 0);
        staying.slice(count).forEach(cloud => { cloud.target = 0; });
        for (let i = staying.length; i < count; i++) {
            const y = Math.random() * 0.3;
            clouds.push({ sprite: i % 4, x: Math.random() * 1.4 - 0.2, y, size: 1.25 - y * 1.8 + Math.random() * 0.25,
                          speed: 0.004 + Math.random() * 0.006, alpha: cloudSprites.length && oldSprites ? 0 : 1, target: 1 });
        }
    }

    function drawSky(time) {
        const cover = look.clouds || 0;
        // Stars and the moon on a clear night
        const night = (1 - light) * (1 - light);
        const clear = 1 - cover * 0.9;
        const eclipse = wonders.eclipse || 0, blood = wonders.bloodmoon || 0;
        const seconds = Math.min(0.05, Math.max(0, time - skyClock));
        skyClock = time;
        if (night * clear > 0.02) {
            stars.forEach(star => {
                const twinkle = 0.5 + 0.5 * Math.sin(time * 1.7 + star.phase * 3);
                ctx.fillStyle = `rgba(255, 255, 255, ${(night * clear * (0.35 + 0.6 * twinkle)).toFixed(3)})`;
                ctx.beginPath();
                ctx.arc(star.x * width, star.y * height, star.r, 0, Math.PI * 2);
                ctx.fill();
            });
        }
        // The moon: bigger and deep red in a total lunar eclipse; in front of the sun in a solar one
        const moon = Math.max(night * clear, 0.9 * blood) * (eclipse > 0.02 ? 0 : 1);
        if (moon > 0.02) {
            const [mx, my] = [width * 0.18, height * 0.1];
            const reach = 70 + 60 * blood;
            const glowColor = mix([220, 230, 255], [255, 70, 40], blood);
            const halo = ctx.createRadialGradient(mx, my, 0, mx, my, reach);
            halo.addColorStop(0, rgba(glowColor, ((0.22 + 0.2 * blood) * moon).toFixed(3)));
            halo.addColorStop(1, rgba(glowColor, 0));
            ctx.fillStyle = halo;
            ctx.fillRect(mx - reach, my - reach, reach * 2, reach * 2);
            ctx.fillStyle = rgba(mix([242, 244, 255], [196, 56, 34], blood), (0.9 * moon).toFixed(3));
            ctx.beginPath();
            ctx.arc(mx, my, 10 + 7 * blood, 0, Math.PI * 2);
            ctx.fill();
            if (blood > 0.05) {
                // the Earth's shadow: darker toward one edge
                const shadow = ctx.createRadialGradient(mx - 9, my - 5, 2, mx, my, 10 + 7 * blood);
                shadow.addColorStop(0, 'rgba(60, 8, 6, 0)');
                shadow.addColorStop(1, `rgba(60, 8, 6, ${(0.55 * blood).toFixed(3)})`);
                ctx.fillStyle = shadow;
                ctx.beginPath();
                ctx.arc(mx, my, 10 + 7 * blood, 0, Math.PI * 2);
                ctx.fill();
            }
        }
        // The sun's glow by day, golden toward sunset
        const sun = light * (1 - cover * 0.8);
        if (sun > 0.02) {
            const [sx, sy] = [width * 0.82, height * (0.02 + 0.2 * (1 - sunLight))];
            const glow = ctx.createRadialGradient(sx, sy, 0, sx, sy, height * 0.55);
            glow.addColorStop(0, rgba(mix([255, 246, 220], skyBottom, 1 - light), (0.4 * sun).toFixed(3)));
            glow.addColorStop(1, rgba(skyBottom, 0));
            ctx.fillStyle = glow;
            ctx.fillRect(0, 0, width, height);
        }
        drawWonders(time, seconds, night * clear);
        // An overcast deck closing over the top of the sky, then the clouds drifting by
        if (cover >= 0.9) {
            const [top] = cloudColors();
            const deck = ctx.createLinearGradient(0, 0, 0, height * 0.4);
            deck.addColorStop(0, rgba(top, 0.55));
            deck.addColorStop(1, rgba(top, 0));
            ctx.fillStyle = deck;
            ctx.fillRect(0, 0, width, height * 0.4);
        }
        const unit = width / 1500;
        const base = 0.55 + 0.4 * light;
        clouds.forEach(cloud => {
            const sprite = cloudSprites[cloud.sprite];
            const w = sprite.width * cloud.size * unit;
            const h = sprite.height * cloud.size * unit;
            const [x, y] = [cloud.x * width - w / 2, cloud.y * height - h * 0.55];
            if (oldSprites && spriteBlend < 1) {
                ctx.globalAlpha = base * cloud.alpha * (1 - spriteBlend);
                ctx.drawImage(oldSprites[cloud.sprite], x, y, w, h);
            }
            ctx.globalAlpha = base * cloud.alpha * (oldSprites ? spriteBlend : 1);
            ctx.drawImage(sprite, x, y, w, h);
        });
        ctx.globalAlpha = 1;
    }

    // The rare things in the sky: the moon crossing the sun, the aurora, shooting stars, a rainbow
    const RAINBOW = [[255, 60, 60], [255, 150, 40], [255, 225, 70], [80, 210, 110], [70, 160, 255], [90, 90, 230], [160, 90, 220]];
    function drawWonders(time, seconds, darkness) {
        const eclipse = wonders.eclipse || 0;
        if (eclipse > 0.01) {
            // the sun's disc, the moon sliding over it from the left, and the corona at totality
            const [sx, sy] = [width * 0.82, height * (0.06 + 0.16 * (1 - sunLight))];
            const size = 15;
            if (eclipse > 0.6) {
                const corona = ctx.createRadialGradient(sx, sy, size * 0.9, sx, sy, size * 4);
                corona.addColorStop(0, `rgba(255, 250, 236, ${(0.7 * (eclipse - 0.6) / 0.4).toFixed(3)})`);
                corona.addColorStop(0.35, `rgba(255, 244, 220, ${(0.22 * (eclipse - 0.6) / 0.4).toFixed(3)})`);
                corona.addColorStop(1, 'rgba(255, 244, 220, 0)');
                ctx.fillStyle = corona;
                ctx.fillRect(sx - size * 4, sy - size * 4, size * 8, size * 8);
            }
            ctx.fillStyle = `rgba(255, 246, 220, ${Math.min(1, eclipse * 3).toFixed(3)})`;
            ctx.beginPath();
            ctx.arc(sx, sy, size, 0, Math.PI * 2);
            ctx.fill();
            ctx.fillStyle = rgb(mix(skyTop, [4, 5, 12], 0.6));
            ctx.beginPath();
            ctx.arc(sx - (1 - eclipse) * size * 2.15, sy, size * 1.03, 0, Math.PI * 2);
            ctx.fill();
        }
        const aurora = (wonders.aurora || 0) * (0.35 + 0.65 * darkness);
        if (aurora > 0.02) {
            // curtains of green with a violet one between, swaying; each a row of soft upright strips
            ctx.save();
            ctx.globalCompositeOperation = 'lighter';
            for (let band = 0; band < 3; band++) {
                const color = band === 1 ? [150, 96, 255] : [70, 255, 170];
                for (let x = 0; x < width; x += 18) {
                    const wave = Math.sin(x * 0.004 + time * 0.25 + band * 2.1) + 0.5 * Math.sin(x * 0.011 - time * 0.4 + band);
                    const tall = height * (0.3 + 0.1 * wave + 0.05 * band);
                    const y = height * (0.04 + band * 0.045 + 0.03 * Math.sin(x * 0.003 + time * 0.15 + band * 1.3));
                    const strength = aurora * (0.13 + 0.1 * (0.5 + 0.5 * Math.sin(x * 0.02 + time * 0.9 + band * 4)));
                    const strip = ctx.createLinearGradient(0, y, 0, y + tall);
                    strip.addColorStop(0, rgba(color, 0));
                    strip.addColorStop(0.25, rgba(color, strength.toFixed(3)));
                    strip.addColorStop(1, rgba(color, 0));
                    ctx.fillStyle = strip;
                    ctx.fillRect(x, y, 19, tall);
                }
            }
            ctx.restore();
        }
        const shower = (wonders.meteors || 0) * darkness;
        if (shower > 0.02 && !still && Math.random() < shower * seconds * 2.4) {
            const speed = 520 + Math.random() * 520;
            meteors.push({ x: (0.15 + Math.random() * 0.95) * width, y: Math.random() * height * 0.26, vx: -speed, vy: speed * (0.35 + Math.random() * 0.3),
                           age: 0, life: 0.45 + Math.random() * 0.5 });
        }
        meteors = meteors.filter(star => star.age < star.life);
        meteors.forEach(star => {
            star.age += seconds;
            star.x += star.vx * seconds;
            star.y += star.vy * seconds;
            const glow = Math.sin(Math.PI * star.age / star.life) * Math.max(shower, 0.3);
            const tail = ctx.createLinearGradient(star.x, star.y, star.x - star.vx * 0.11, star.y - star.vy * 0.11);
            tail.addColorStop(0, `rgba(255, 255, 255, ${(0.95 * glow).toFixed(3)})`);
            tail.addColorStop(1, 'rgba(190, 215, 255, 0)');
            ctx.strokeStyle = tail;
            ctx.lineWidth = 1.7;
            ctx.beginPath();
            ctx.moveTo(star.x, star.y);
            ctx.lineTo(star.x - star.vx * 0.11, star.y - star.vy * 0.11);
            ctx.stroke();
        });
        const rainbow = (wonders.rainbow || 0) * light;
        if (rainbow > 0.02) {
            ctx.lineWidth = 6;
            RAINBOW.forEach((color, index) => {
                ctx.strokeStyle = rgba(color, (0.3 * rainbow).toFixed(3));
                ctx.beginPath();
                ctx.arc(width * 0.5, height * 0.52, width * 0.34 - index * 6, Math.PI * 1.06, Math.PI * 1.94);
                ctx.stroke();
            });
        }
    }

    function frame(now) {
        const seconds = Math.min(0.05, (now - last) / 1000);
        last = now;
        // what's in the sky comes and goes over a couple of seconds
        const kinds = new Set([...Object.keys(wonders), ...Object.keys(wondersWanted)]);
        kinds.forEach(kind => {
            const wanted = wondersWanted[kind] || 0;
            const shownNow = wonders[kind] || 0;
            wonders[kind] = still ? wanted : shownNow + (wanted - shownNow) * (1 - Math.exp(-seconds / 1.2));
            if (Math.abs(wonders[kind] - wanted) > 0.002 || (kind === 'meteors' && meteors.length)) dirty = true;
        });
        // Fade out to the next track, then fade it in
        if (waiting) {
            shown = Math.max(0, shown - seconds / 0.5);
            if (shown === 0) {
                track = waiting;
                waiting = null;
            }
        } else if (track && shown < 1) {
            shown = Math.min(1, shown + seconds / 0.9);
        }
        if (!still) {
            const racing = document.body.classList.contains('racing') ? 2 : 1;
            go += ((raceMotion.driving(now) ? 1 : 0) - go) * (1 - Math.exp(-seconds / 0.5));
            phase += seconds * pace * racing * go / LAP_SECONDS;
            orbit += seconds * Math.PI * 2 / ORBIT_SECONDS;
            const glide = 1 - Math.exp(-seconds / 0.6);
            field.forEach(car => { car.behind += (car.target - car.behind) * glide; });
        }
        if (!still) {
            clouds.forEach(cloud => {
                cloud.x += cloud.speed * seconds;
                if (cloud.x > 1.3) cloud.x = -0.3;
            });
        }
        // Clouds coming and going fade over a few seconds, and so do their new colors
        const ease = still ? 1 : Math.min(1, seconds / 3);
        clouds.forEach(cloud => { cloud.alpha += (cloud.target - cloud.alpha) * (still ? 1 : Math.min(1, seconds * 0.6)); });
        clouds = clouds.filter(cloud => cloud.target > 0 || cloud.alpha > 0.02);
        if (spriteBlend < 1) {
            spriteBlend = Math.min(1, spriteBlend + ease);
            dirty = true;
        }
        if (!still || dirty || waiting || shown < 1) {
            draw(now / 1000);
            drawSky(now / 1000);
            dirty = false;
        }
        requestAnimationFrame(frame);
    }

    resize();
    window.addEventListener('resize', resize);
    requestAnimationFrame(frame);

    return {
        // spec: { outline, start, direction }
        setTrack(spec) {
            if (!spec || !spec.outline || (waiting || track)?.outline === spec.outline) {
                return;
            }
            const next = build(spec);
            if (track) {
                waiting = next;
            } else {
                track = next;
            }
            dirty = true;
        },
        // cars: [{ number, behind, slot }], behind in laps; cars missing from the list keep cruising
        setField(cars) {
            if (field.has(0) && !cars.some(car => car.number === 0)) {
                field = new Map();
            }
            cars.forEach(car => {
                const shownCar = field.get(car.number);
                if (shownCar) {
                    shownCar.target = car.behind;
                } else {
                    field.set(car.number, { behind: car.behind, target: car.behind, slot: car.slot });
                }
            });
            dirty = true;
        },
        setPace(value) {
            pace = value;
        },
        // Lines the field up behind the start/finish line, for the start of a race
        toGrid() {
            phase = 0;
            dirty = true;
        },
        // The time of day and the weather: the sky's colors, the ground, the clouds, and
        // what's falling. hour is local time at the track; condition a key of WEATHER.
        // sights is what's in the sky right now (the race's "sky"): an eclipse takes the light,
        // a blood moon reddens the night, the worst of an extreme darkens everything
        setScene(hour, condition, sights = []) {
            if (!sceneSet) {
                sceneSet = true;
                settle(document.documentElement);   // the first sky goes straight on
            }
            const sky = skyFor(hour, condition);
            wondersWanted = Object.fromEntries(sights.map(item => [item.kind, item.amount]));
            const { eclipse = 0, bloodmoon = 0, aurora = 0, surge = 0 } = wondersWanted;
            sunLight = sky.light;
            light = sky.light * (1 - 0.9 * eclipse);
            look = lookOf(condition);
            if (eclipse) {
                sky.top = mix(sky.top, [8, 10, 28], 0.92 * eclipse);
                sky.bottom = mix(sky.bottom, [96, 64, 78], 0.8 * eclipse);     // a sunset all the way round the horizon
            }
            if (bloodmoon) {
                sky.top = mix(sky.top, [44, 8, 12], 0.4 * bloodmoon);
                sky.bottom = mix(sky.bottom, [84, 22, 18], 0.35 * bloodmoon);
            }
            if (aurora) {
                sky.top = mix(sky.top, [10, 40, 44], 0.3 * aurora);
                sky.bottom = mix(sky.bottom, [22, 96, 78], 0.4 * aurora);
            }
            if (surge) {
                const murk = look.fx === 'sand' ? [70, 44, 22] : look.fx === 'heat' ? [120, 54, 22] : look.fx === 'snow' || look.fx === 'blizzard' ? [150, 160, 176] : [10, 13, 22];
                sky.top = mix(sky.top, murk, 0.5 * surge);
                sky.bottom = mix(sky.bottom, murk, 0.4 * surge);
            }
            weatherFx.boost(1 + surge);
            holder.classList.toggle('is-gusting', surge > 0.3);
            skyTop = sky.top;
            skyBottom = sky.bottom;
            let ground = mix([6, 7, 11], [30, 40, 54], light);
            if (look.fx === 'snow' || look.fx === 'blizzard') ground = mix(ground, [150, 162, 180], 0.3 * (0.4 + 0.6 * light));
            if (look.fx === 'sand') ground = mix(ground, [120, 82, 48], 0.45);
            holder.style.setProperty('--sky-top', rgb(sky.top));
            holder.style.setProperty('--sky-bottom', rgb(sky.bottom));
            holder.style.setProperty('--ground-far', rgb(mix(sky.bottom, ground, 0.55)));
            holder.style.setProperty('--ground', rgb(ground));
            setClouds();
            weatherFx.set(look.fx || null, look);
            // Every window shares one glass, tinted for the light: clear and pale by day,
            // smoky at night and under storm clouds
            const shade = light * (1 - (look.dark || 0) * 0.6);
            const tint = mix([22, 24, 38], [62, 72, 92], shade);
            document.documentElement.style.setProperty('--glass', `rgba(${tint.join(', ')}, ${(0.56 - 0.06 * shade).toFixed(2)})`);
            dirty = true;
        }
    };
}

// ---------------------------------------------------------------------------
// Weather you can see: rain at different depths with a bit of wind (up to a
// sideways typhoon), hail that bounces, snow that sways (up to a blizzard),
// blowing sand, heat shimmer, drifting fog, and lightning. One engine draws it
// on the weather widget, with water beads on the glass, and across the whole
// backdrop, with bolts in the sky. There's more of it on a bigger canvas.
// ---------------------------------------------------------------------------

const WEATHER_FX = {
    rain:     { type: 'streak', count: 80,  wind: 0.16, speed: [260, 780],  length: [6, 20],  beads: 16 },
    downpour: { type: 'streak', count: 190, wind: 0.24, speed: [420, 1050], length: [10, 30], beads: 28 },
    storm:    { type: 'streak', count: 150, wind: 0.32, speed: [380, 950],  length: [8, 26],  beads: 22, lightning: 1 },
    typhoon:  { type: 'streak', count: 260, wind: 0.95, speed: [520, 1250], length: [12, 34], beads: 30, lightning: 0.7 },
    hail:     { type: 'pellet', count: 70,  wind: 0.12, speed: [320, 620],  size: [1, 2.6],   beads: 8 },
    snow:     { type: 'flake',  count: 90,  wind: 0.35, speed: [22, 60],    size: [0.8, 2.8] },
    blizzard: { type: 'flake',  count: 280, wind: 2.6,  speed: [90, 220],   size: [0.7, 2.4] },
    sand:     { type: 'dust',   count: 170, speed: [180, 420], length: [4, 14] },
    heat:     { type: 'shimmer', count: 9 },
    fog:      { type: 'fog' }
};

function createWeatherFX(canvas, { glass = false, bolts = false } = {}) {
    if (!canvas) {
        return { set() {}, boost() {} };
    }
    const ctx = canvas.getContext('2d');
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const fullScreen = !canvas.clientWidth || canvas.classList.contains('weather-canvas');
    let width = 0, height = 0, scale = 1;
    let kind = null, fx = null, look = {};
    let running = false;
    let last = 0;
    let parts = [], beads = [], banks = [];
    let flash = 0, nextFlash = 0, bolt = null;
    let wanted;                              // the kind last asked for
    let switchTimer = null;
    let more = 1;                            // how much more of it than usual (boost): the worst of an extreme

    const between = ([low, high]) => low + Math.random() * (high - low);

    function resize() {
        const ratio = Math.min(window.devicePixelRatio || 1, fullScreen ? 1.25 : 2);
        width = fullScreen ? window.innerWidth : canvas.clientWidth;
        height = fullScreen ? window.innerHeight : canvas.clientHeight;
        canvas.width = Math.round(width * ratio);
        canvas.height = Math.round(height * ratio);
        ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
        scale = Math.min(7, Math.max(1, (width * height) / (240 * 170)));
    }

    function spawn(anywhere) {
        const depth = 0.3 + Math.random() * 0.7;
        const part = { depth, x: Math.random() * (width + 80) - 40, y: anywhere ? Math.random() * height : -30 - Math.random() * 60 };
        // What falls with the wind comes in over the top edge and, blown sideways, over the
        // left edge too: as much over each as crosses it, so it falls evenly everywhere.
        // (From the top alone, the wind leaves the lower left dry; from the side alone, the
        // upper right.)
        const drift = (fx.wind || 0) * height;
        if (!anywhere && ['streak', 'pellet', 'flake'].includes(fx.type) && Math.random() < drift / (width + drift)) {
            part.x = -20 - Math.random() * 40;
            part.y = Math.random() * height;
        }
        if (fx.type === 'streak') {
            part.length = between(fx.length) * (0.5 + depth * 0.7);
            part.speed = between(fx.speed) * (0.5 + depth * 0.6);
        } else if (fx.type === 'pellet') {
            part.r = between(fx.size) * (0.6 + depth * 0.5);
            part.vy = between(fx.speed) * (0.6 + depth * 0.5);
            part.vx = part.vy * fx.wind;
            part.floor = height * (0.75 + Math.random() * 0.25);
            part.bounced = false;
        } else if (fx.type === 'flake') {
            part.r = between(fx.size) * (0.5 + depth * 0.7);
            part.vy = between(fx.speed) * (0.5 + depth * 0.7);
            part.phase = Math.random() * Math.PI * 2;
        } else if (fx.type === 'dust') {
            part.x = anywhere ? part.x : -30 - Math.random() * 80;
            part.y = Math.random() * height;
            part.length = between(fx.length) * (0.5 + depth);
            part.vx = between(fx.speed) * (0.5 + depth * 0.7);
            part.vy = (Math.random() - 0.3) * 30;
        } else if (fx.type === 'shimmer') {
            part.y = anywhere ? Math.random() * height : height + 10;
            part.speed = 8 + Math.random() * 14;
            part.wave = 6 + Math.random() * 10;
        }
        return part;
    }

    const newBead = () => ({ x: Math.random() * width, y: Math.random() * height, r: 1 + Math.random() * 2.6,
                             slide: Math.random() < 0.35 ? 8 + Math.random() * 26 : 0 });

    function seed() {
        const count = fx.count ? Math.round(fx.count * scale * more) : 0;
        parts = Array.from({ length: count }, () => spawn(true));
        beads = glass && fx.beads ? Array.from({ length: fx.beads }, newBead) : [];
        const haze = look.haze || 0;
        banks = fx.type === 'fog' || haze > 0.25
            ? Array.from({ length: 6 }, () => ({ x: Math.random() * width, y: height * (0.15 + Math.random() * 0.8),
                                                 r: width * (0.25 + Math.random() * 0.35), speed: 6 + Math.random() * 14 }))
            : [];
        flash = 0;
        nextFlash = performance.now() + 1500 + Math.random() * 3000;
    }

    // A jagged bolt from the top of the sky
    function makeBolt() {
        const points = [[width * (0.15 + Math.random() * 0.7), -10]];
        let [x, y] = points[0];
        const bottom = height * (0.25 + Math.random() * 0.3);
        while (y < bottom) {
            x += (Math.random() - 0.5) * 60;
            y += 18 + Math.random() * 30;
            points.push([x, y]);
        }
        return points;
    }

    function draw(now) {
        ctx.clearRect(0, 0, width, height);
        if (!fx) {
            return;
        }
        const hazeColor = look.hazeColor || [222, 228, 238];
        const haze = look.haze || 0;

        // Fog and dust over everything, and banks of it drifting past
        if (haze > 0) {
            ctx.fillStyle = `rgba(${hazeColor.join(',')}, ${(haze * (glass ? 0.45 : 0.3)).toFixed(3)})`;
            ctx.fillRect(0, 0, width, height);
        }
        banks.forEach(bank => {
            const gradient = ctx.createRadialGradient(bank.x, bank.y, 0, bank.x, bank.y, bank.r);
            gradient.addColorStop(0, `rgba(${hazeColor.join(',')}, ${(0.18 + haze * 0.25).toFixed(3)})`);
            gradient.addColorStop(1, `rgba(${hazeColor.join(',')}, 0)`);
            ctx.fillStyle = gradient;
            ctx.fillRect(bank.x - bank.r, bank.y - bank.r, bank.r * 2, bank.r * 2);
        });

        ctx.lineCap = 'round';
        if (fx.type === 'streak') {
            parts.forEach(part => {
                ctx.strokeStyle = `rgba(214, 228, 255, ${(0.16 + 0.42 * part.depth).toFixed(2)})`;
                ctx.lineWidth = 0.5 + 0.9 * part.depth;
                ctx.beginPath();
                ctx.moveTo(part.x, part.y);
                ctx.lineTo(part.x - part.length * fx.wind, part.y - part.length);
                ctx.stroke();
            });
        } else if (fx.type === 'pellet') {
            ctx.fillStyle = 'rgba(240, 246, 255, 0.85)';
            parts.forEach(part => {
                ctx.beginPath();
                ctx.arc(part.x, part.y, part.r, 0, Math.PI * 2);
                ctx.fill();
            });
        } else if (fx.type === 'flake') {
            parts.forEach(part => {
                ctx.fillStyle = `rgba(255, 255, 255, ${(0.45 + 0.5 * part.depth).toFixed(2)})`;
                ctx.beginPath();
                ctx.arc(part.x, part.y, part.r, 0, Math.PI * 2);
                ctx.fill();
            });
        } else if (fx.type === 'dust') {
            parts.forEach(part => {
                ctx.strokeStyle = `rgba(232, 180, 118, ${(0.18 + 0.4 * part.depth).toFixed(2)})`;
                ctx.lineWidth = 0.6 + part.depth;
                ctx.beginPath();
                ctx.moveTo(part.x, part.y);
                ctx.lineTo(part.x - part.length, part.y - part.length * part.vy / part.vx);
                ctx.stroke();
            });
        } else if (fx.type === 'shimmer') {
            ctx.lineWidth = 1.2;
            parts.forEach(part => {
                ctx.strokeStyle = `rgba(255, 196, 140, ${(0.06 + 0.08 * part.depth).toFixed(3)})`;
                ctx.beginPath();
                for (let x = 0; x <= width; x += 12) {
                    const y = part.y + Math.sin(x / 40 + now / 380 + part.wave) * part.wave * 0.5;
                    if (x === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
                }
                ctx.stroke();
            });
        }

        // Beads on the glass: a soft dark edge and a bright highlight
        beads.forEach(bead => {
            const shine = ctx.createRadialGradient(bead.x - bead.r * 0.35, bead.y - bead.r * 0.4, 0, bead.x, bead.y, bead.r);
            shine.addColorStop(0, 'rgba(255, 255, 255, 0.75)');
            shine.addColorStop(0.45, 'rgba(220, 232, 255, 0.18)');
            shine.addColorStop(1, 'rgba(10, 20, 40, 0.35)');
            ctx.fillStyle = shine;
            ctx.beginPath();
            ctx.arc(bead.x, bead.y, bead.r, 0, Math.PI * 2);
            ctx.fill();
        });

        // Lightning: the sky flashes, flickers, and on the backdrop a bolt comes down
        if (flash > 0) {
            ctx.fillStyle = `rgba(225, 232, 255, ${(flash * (glass ? 0.55 : 0.35)).toFixed(3)})`;
            ctx.fillRect(0, 0, width, height);
            if (bolt) {
                ctx.strokeStyle = `rgba(255, 255, 255, ${flash.toFixed(3)})`;
                ctx.shadowColor = 'rgba(170, 190, 255, 0.9)';
                ctx.shadowBlur = 18;
                ctx.lineWidth = 2.2;
                ctx.beginPath();
                bolt.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
                ctx.stroke();
                ctx.shadowBlur = 0;
            }
        }
    }

    function step(seconds, now) {
        parts.forEach((part, i) => {
            if (fx.type === 'streak') {
                part.y += part.speed * seconds;
                part.x += part.speed * seconds * fx.wind;
                if (part.y - part.length > height || part.x - part.length > width + 40) parts[i] = spawn(false);
            } else if (fx.type === 'pellet') {
                part.y += part.vy * seconds;
                part.x += part.vx * seconds;
                if (!part.bounced && part.y > part.floor) {
                    part.bounced = true;              // hits the ground and hops
                    part.vy = -part.vy * 0.28;
                    part.vx = (Math.random() - 0.5) * 80;
                } else if (part.bounced) {
                    part.vy += 900 * seconds;
                }
                if (part.y > height + 10 || (part.bounced && part.y > part.floor + 30)) parts[i] = spawn(false);
            } else if (fx.type === 'flake') {
                part.phase += seconds * 1.8;
                part.y += part.vy * seconds;
                part.x += (fx.wind * part.vy + Math.sin(part.phase) * 14) * seconds;
                if (part.y - part.r > height || part.x - part.r > width + 30) parts[i] = spawn(false);
            } else if (fx.type === 'dust') {
                part.x += part.vx * seconds;
                part.y += part.vy * seconds;
                if (part.x - part.length > width + 30) parts[i] = spawn(false);
            } else if (fx.type === 'shimmer') {
                part.y -= part.speed * seconds;
                if (part.y < -20) parts[i] = spawn(false);
            }
        });
        beads.forEach((bead, i) => {
            bead.y += bead.slide * seconds;
            if (bead.y - bead.r > height || Math.random() < 0.002) beads[i] = newBead();
        });
        banks.forEach(bank => {
            bank.x += bank.speed * seconds;
            if (bank.x - bank.r > width) bank.x = -bank.r;
        });
        if (fx.lightning) {
            flash = Math.max(0, flash - seconds * 2.6);
            if (now > nextFlash) {
                flash = 1;
                bolt = bolts && Math.random() < 0.8 ? makeBolt() : null;
                // a quick second flicker now and then
                nextFlash = now + (Math.random() < 0.35 ? 140 : (2500 + Math.random() * 6000) / fx.lightning);
            }
        }
    }

    function frame(now) {
        if (!fx) {
            running = false;
            ctx.clearRect(0, 0, width, height);
            return;
        }
        const seconds = Math.min(0.05, (now - last) / 1000);
        last = now;
        step(seconds, now);
        draw(now);
        requestAnimationFrame(frame);
    }

    window.addEventListener('resize', () => {
        if (fx) {
            resize();
            seed();
        }
    });

    return {
        // kind: a key of WEATHER_FX, or null for none; weatherLook: the haze and its color.
        // A change of weather fades the old one out and the new one in, rather than cutting.
        // more (or the usual amount) of whatever is falling
        boost(amount) {
            const rounded = Math.round(amount * 4) / 4;
            if (rounded !== more) {
                more = rounded;
                if (fx) seed();
            }
        },
        set(nextKind, weatherLook = {}) {
            if (nextKind === wanted) {
                return;
            }
            const first = wanted === undefined;
            wanted = nextKind;
            clearTimeout(switchTimer);
            if (first || reduceMotion || !fx) {
                start(nextKind, weatherLook, !first && !reduceMotion);
                return;
            }
            canvas.style.transition = 'opacity 1.4s ease';
            canvas.style.opacity = '0';
            switchTimer = setTimeout(() => start(nextKind, weatherLook, true), 1400);
        }
    };

    function start(nextKind, weatherLook, fadeIn) {
        kind = nextKind;
        fx = nextKind ? WEATHER_FX[nextKind] : null;
        look = weatherLook;
        if (!fx) {
            canvas.style.opacity = '';
            return;
        }
        resize();
        seed();
        if (fadeIn) {
            canvas.style.transition = 'none';
            canvas.style.opacity = '0';
            requestAnimationFrame(() => requestAnimationFrame(() => {
                canvas.style.transition = 'opacity 1.6s ease';
                canvas.style.opacity = '';
            }));
        }
        if (reduceMotion) {
            draw(performance.now());
            return;
        }
        if (!running) {
            running = true;
            last = performance.now();
            requestAnimationFrame(frame);
        }
    }
}

// ---------------------------------------------------------------------------
// Scrolling text, like long song titles in Apple Music: text that doesn't fit
// pauses, glides left to show the rest, and loops. Text that fits stays still.
// ---------------------------------------------------------------------------

// ---------------------------------------------------------------------------
// Scrolling areas fade out at whichever edge has more beyond it, the same
// everywhere (.more-above and .more-below in the stylesheet). Kept up to date
// as one scrolls, as the window changes size, and as what's on the page changes.
// ---------------------------------------------------------------------------
const SCROLL_AREAS = '.track-options, .home-board-scroll, .feed-list, .race-log, .race-brief, #end-results, .end-view.is-over, '
    + '.dc-split-left, .dc-split-scroll, .settings-card';

function fadeScrollArea(area) {
    const more = area.scrollHeight - area.clientHeight > 4;
    area.classList.toggle('more-above', more && area.scrollTop > 4);
    area.classList.toggle('more-below', more && area.scrollTop + area.clientHeight < area.scrollHeight - 4);
}

let scrollFadesDue = false;
function fadeScrollAreas() {
    if (scrollFadesDue) return;
    scrollFadesDue = true;
    setTimeout(() => {
        scrollFadesDue = false;
        document.querySelectorAll(SCROLL_AREAS).forEach(fadeScrollArea);
    }, 120);
}

document.addEventListener('scroll', event => {
    if (event.target instanceof Element && event.target.matches(SCROLL_AREAS)) fadeScrollArea(event.target);
}, { capture: true, passive: true });
window.addEventListener('resize', fadeScrollAreas);
new MutationObserver(fadeScrollAreas).observe(document.documentElement,
    { childList: true, subtree: true, attributes: true, attributeFilter: ['hidden', 'class'] });
fadeScrollAreas();

const MARQUEE_SPEED = 32;            // pixels per second

function setMarquee(element, content) {
    const nodes = typeof content === 'string' ? [document.createTextNode(content)] : content;
    const text = nodes.map(node => node.textContent).join('');
    if (element.dataset.marqueeText === text && element.querySelector('.marquee-track')) {
        return;                      // unchanged, so a running scroll keeps going
    }
    element.dataset.marqueeText = text;
    element.classList.add('marquee');

    const item = document.createElement('span');
    item.className = 'marquee-item';
    item.append(...nodes);
    const track = document.createElement('span');
    track.className = 'marquee-track';
    track.append(item);
    element.replaceChildren(track);
    fitMarquee(element);
}

function fitMarquee(element) {
    const track = element.querySelector('.marquee-track');
    if (!track) {
        return;
    }
    const item = track.firstElementChild;
    track.querySelectorAll('[data-clone]').forEach(clone => clone.remove());
    element.classList.remove('is-scrolling');

    if (item.scrollWidth > element.clientWidth + 1) {
        element.classList.add('is-scrolling');          // adds the gap after the text
        const clone = item.cloneNode(true);
        clone.dataset.clone = '';
        clone.setAttribute('aria-hidden', 'true');
        track.append(clone);
        const shift = item.offsetWidth;
        element.style.setProperty('--marquee-shift', `${shift}px`);
        element.style.setProperty('--marquee-duration', `${(shift / MARQUEE_SPEED / 0.75).toFixed(2)}s`);
    }
}

function refitMarquees() {
    document.querySelectorAll('.marquee').forEach(fitMarquee);
}

// A name that scrolls like Apple Music when it doesn't fit, instead of ending in "…". Made
// before it's on the page, so fitNames() measures it once it is.
function scrollingName(className, text) {
    const name = el('span', className);
    setMarquee(name, text);
    return name;
}

function fitNames(root) {
    if (root) root.querySelectorAll('.marquee').forEach(fitMarquee);
}

let marqueeResize;
window.addEventListener('resize', () => {
    clearTimeout(marqueeResize);
    marqueeResize = setTimeout(refitMarquees, 150);
});
if (document.fonts) {
    document.fonts.ready.then(refitMarquees);
}

// ---------------------------------------------------------------------------
// Shared helpers
// ---------------------------------------------------------------------------

async function getJSON(url) {
    const response = await fetch(url);
    return response.json();
}

async function postJSON(url, body = {}) {
    const response = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
    });
    return response.json();
}

// Browsers keep images a week: a picture redrawn under the same name gets a new number here
const PROFILE_VERSION = 2;
function profileUrl(image) {
    return `url('/static/images/profiles/${image}?v=${PROFILE_VERSION}')`;
}

function isPlayer(car) {
    return car.ai_or_player !== 3;
}

async function resetAndGoToSetup() {
    try {
        await postJSON('/api/race/reset');
    } finally {
        window.location.href = '/';
    }
}

/**
 * Creates one row per car in a standings table and returns fill(cars, context).
 * Each column is { numeric: bool, render: (cell, car, place, context) => void }.
 */
function createStandings(tbody, columns, rowCount = 16) {
    const rows = Array.from({ length: rowCount }, () => {
        const tr = document.createElement('tr');
        tr.tabIndex = 0;                     // arrow keys move between rows, Return opens the driver
        const cells = columns.map(column => {
            const td = document.createElement('td');
            td.textContent = '--';
            if (column.numeric) {
                td.className = 'num';
            }
            tr.appendChild(td);
            return td;
        });
        tbody.appendChild(tr);
        return { tr, cells };
    });

    return function fill(cars, context = {}) {
        cars.forEach((car, index) => {
            const row = rows[index];
            if (!row) {
                return;
            }
            row.tr.classList.toggle('player-row', isPlayer(car));
            row.tr.classList.toggle('player-1', car.ai_or_player === 1);
            row.tr.classList.toggle('player-2', car.ai_or_player === 2);
            row.tr.classList.toggle('is-out', Boolean(car.out));       // out of the race
            row.tr.classList.toggle('is-selected', car.name === selectedDriver);
            columns.forEach((column, i) => column.render(row.cells[i], car, index + 1, context));
        });
    };
}

// Small DOM helper: el('span', 'class names', 'text')
// Times as racing writes them, now that a lap can be well over a minute:
// a lap 31.280 or 1:23.280, a gap 1.48 or 1:02.5, a race 59:14.7 or 1:23:14.7
const clockText = (seconds, places, width) => (seconds < 60 ? seconds.toFixed(places)
    : `${Math.floor(seconds / 60)}:${(seconds % 60).toFixed(places).padStart(width, '0')}`);
const lapText = seconds => clockText(seconds, 3, 6);
const gapText = seconds => clockText(seconds, seconds < 60 ? 2 : 1, 4);
const raceText = seconds => (seconds < 3600 ? clockText(seconds, 1, 4)
    : `${Math.floor(seconds / 3600)}:${String(Math.floor(seconds / 60) % 60).padStart(2, '0')}:${(seconds % 60).toFixed(1).padStart(4, '0')}`);

// A lap as the radio and the feed label it: L12, or Pre for what was said before the start
const lapLabel = lap => (lap > 0 ? `L${lap}` : 'Pre');

// When something was said, on the race clock (real seconds from the green flag, negative
// before it), the way a social feed shows it: now, 40s ago, 12m ago, 1h 5m ago
function agoText(seconds) {
    if (seconds < 5) return 'now';
    if (seconds < 60) return `${Math.floor(seconds)}s ago`;
    const minutes = Math.floor(seconds / 60);
    if (minutes < 60) return `${minutes}m ago`;
    const hours = Math.floor(minutes / 60);
    return minutes % 60 ? `${hours}h ${minutes % 60}m ago` : `${hours}h ago`;
}

// The local time at the track that many seconds after the start: "3:42 pm"
function trackClock(track, at) {
    if (!track || track.start_time === undefined) return '';
    const minutes = (((track.start_time + at / 60) % 1440) + 1440) % 1440;
    const hour = Math.floor(minutes / 60);
    return `${hour % 12 || 12}:${String(Math.floor(minutes % 60)).padStart(2, '0')} ${hour < 12 ? 'am' : 'pm'}`;
}

// A "12m ago" that keeps itself current (tickAgo rewrites it), with the local time at the
// track and the weather then on hover. Empty for an item from a server that doesn't time them.
function agoLabel(item, track, className = 'said-ago') {
    const label = el('span', className);
    if (typeof item.at !== 'number') return label;
    label.dataset.at = item.at;
    const sky = item.sky ? `${item.sky}${typeof item.temp === 'number' ? `, ${airText(item.temp)}` : ''}` : '';
    label.title = [trackClock(track, item.at), track && track.short ? `at ${track.short}` : '', sky].filter(Boolean).join(' · ');
    return label;
}

// "ago" is its own span, so a narrow column can show just "12m"
function tickAgo(root, now) {
    if (!root) return;
    root.querySelectorAll('[data-at]').forEach(label => {
        const text = agoText(Math.max(0, now - Number(label.dataset.at)));
        if (label.dataset.shown === text) return;
        label.dataset.shown = text;
        const ago = text.endsWith(' ago');
        label.replaceChildren(ago ? text.slice(0, -4) : text, ...(ago ? [el('span', 'ago-word', ' ago')] : []));
    });
}

// Units follow the series and never mix on one screen: NASCAR in °F and mph, Formula 1 in °C
// and km/h, Sandbox and Endurance as the track's own series would (an oval in °F and mph, a road
// circuit in °C and km/h). The server gives the weather in °F and mph and the tires in °C.
// Settings > Units can hold everything to one or the other; "Auto" is the rule above.
const unitsPicked = () => {
    const picked = localStorage.getItem('units');
    return picked === 'us' || picked === 'metric' ? picked : null;
};
let units = unitsPicked() || 'metric';
function unitsFor(mode, track) {
    if (unitsPicked()) return unitsPicked();
    if (mode === 'nascar') return 'us';
    if (mode === 'f1') return 'metric';
    return track && track.series === 'Oval' ? 'us' : 'metric';
}
function setUnits(mode, track) {
    units = unitsFor(mode, track);
}
const airText = fahrenheit => `${Math.round(units === 'us' ? fahrenheit : (fahrenheit - 32) * 5 / 9)}°`;
const tireTempText = celsius => (units === 'us' ? `${Math.round(celsius * 9 / 5 + 32)}°F` : `${Math.round(celsius)}°C`);
const speedValue = mph => Math.round(units === 'us' ? mph : mph * 1.609344);
const speedUnit = () => (units === 'us' ? 'mph' : 'km/h');
const speedText = mph => `${speedValue(mph)} ${speedUnit()}`;
// A lap's length as the server words it ("2.5 mi", "5.793 km"), in the units picked in Settings
function lengthText(text) {
    const picked = unitsPicked();
    const parts = /^([\d.]+) (mi|km)$/.exec(text || '');
    if (!picked || !parts || (picked === 'us') === (parts[2] === 'mi')) return text;
    const km = parts[2] === 'km' ? Number(parts[1]) : Number(parts[1]) * 1.609344;
    return picked === 'us' ? `${(km / 1.609344).toFixed(3).replace(/\.?0+$/, '')} mi` : `${km.toFixed(3)} km`;
}

// Race control writes in capitals, as the real one does; RS24 shows it in sentence case, the
// drivers' names (in brackets) kept as names: "Car 22 (Moss) out of the race: mechanical"
function controlText(text) {
    return String(text).toLowerCase()
        .replace(/\(([^)]+)\)/g, (_, name) => `(${name.replace(/(^|[\s'-])(\p{L})/gu, (__, lead, letter) => lead + letter.toUpperCase())})`)
        .replace(/(^|· )(\p{L})/gu, (_, lead, letter) => lead + letter.toUpperCase())
        .replace(/(\d)s penalty/, '$1 s penalty');
}

// An SF Symbol (frontend/static/icons, extracted by tools/sf_symbols.swift), drawn in the
// text's colour at the text's size
function icon(name, className = '') {
    const span = document.createElement('span');
    span.className = `icon${className ? ` ${className}` : ''}`;
    span.style.setProperty('--icon', `url("/static/icons/${name}.svg")`);
    span.setAttribute('aria-hidden', 'true');
    return span;
}

// Seven-segment LED digits, drawn as shapes so the clock looks like a real race clock; the
// unlit segments stay faintly visible behind the lit ones
const SEGMENT_DIGITS = {
    '0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc',
    '5': 'afgcd', '6': 'afgedc', '7': 'abc', '8': 'abcdefg', '9': 'abcdfg', '-': 'g', ' ': ''
};

const SEGMENT_SHAPES = (() => {
    const t = 4.4, half = t / 2, gap = 1;
    const left = 2.7, right = 21.3, top = 2.7, mid = 22, bottom = 41.3;
    const across = (y, x1, x2) => `${x1},${y} ${x1 + half},${y - half} ${x2 - half},${y - half} ${x2},${y} ${x2 - half},${y + half} ${x1 + half},${y + half}`;
    const down = (x, y1, y2) => `${x},${y1} ${x + half},${y1 + half} ${x + half},${y2 - half} ${x},${y2} ${x - half},${y2 - half} ${x - half},${y1 + half}`;
    return {
        a: across(top, left + gap, right - gap), b: down(right, top + gap, mid - gap), c: down(right, mid + gap, bottom - gap),
        d: across(bottom, left + gap, right - gap), e: down(left, mid + gap, bottom - gap), f: down(left, top + gap, mid - gap),
        g: across(mid, left + gap, right - gap)
    };
})();

// The LED markup for a string of digits, colons and dashes
function segmentDisplay(text) {
    return [...text].map(char => {
        if (char === ':') {
            return '<svg class="seg-colon" viewBox="0 0 8 44"><rect x="2" y="12" width="4.4" height="4.4"/><rect x="2" y="27" width="4.4" height="4.4"/></svg>';
        }
        const lit = SEGMENT_DIGITS[char] || '';
        const shapes = Object.entries(SEGMENT_SHAPES)
            .map(([name, points]) => `<polygon class="${lit.includes(name) ? 'on' : 'off'}" points="${points}"/>`).join('');
        return `<svg class="seg-digit" viewBox="0 0 24 44">${shapes}</svg>`;
    }).join('');
}

// A driver's last name: "Martin Truex Jr." is Truex (as backend/names.py has it)
const SUFFIXES = new Set(['jr', 'jr.', 'sr', 'sr.', 'ii', 'iii']);
function surname(name) {
    const words = String(name).split(/\s+/).filter(word => !SUFFIXES.has(word.toLowerCase()));
    return words.length ? words[words.length - 1] : name;
}

// A name as shown, first name small and last name big: "Martin Truex Jr." is Martin, then
// Truex Jr. (a Jr. or a III stays with the last name); a one-word name is all last name
function splitName(name) {
    const words = String(name).trim().split(/\s+/);
    if (words.length < 2) return { first: '', last: words[0] || '' };
    const tail = words.length > 2 && SUFFIXES.has(words[words.length - 1].toLowerCase()) ? 2 : 1;
    return { first: words.slice(0, -tail).join(' '), last: words.slice(-tail).join(' ') };
}

function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) {
        node.className = className;
    }
    if (text !== undefined) {
        node.textContent = text;
    }
    return node;
}

// ---------------------------------------------------------------------------
// The driver card: anyone's, opened by clicking a name that carries data-driver, and the same
// card everywhere. Two panes, like a foldable's two screens: on the left who they are (the
// portrait, the name, country, age, number and team, where they're from); on the right two
// records kept apart, the real one (a real driver's 2024 season, or what a film driver did on
// screen) and their record in RS24 (a player has only that one). A back button on top names
// where it was opened from. The home screen's Drivers and Leaderboard tabs open it in their own
// glass; anywhere else it opens over the page.
// ---------------------------------------------------------------------------

const countryOfFlag = flag => {
    if (!flag) return '';
    const code = [...flag].map(letter => String.fromCharCode(letter.codePointAt(0) - 0x1F1E6 + 65)).join('');
    try {
        return new Intl.DisplayNames(['en'], { type: 'region' }).of(code) || '';
    } catch (error) {
        return '';
    }
};

let driverLayer = null;
let driverCardOpener = null;

function closeDriverCard() {
    if (!driverLayer || driverLayer.hidden) return;
    driverLayer.hidden = true;
    document.body.classList.remove('shows-driver-card');
    if (driverCardOpener && document.contains(driverCardOpener)) driverCardOpener.focus({ preventScroll: true });
}

// Small symbols for the activity, drawn like SF Symbols
// Each kind of moment's SF Symbol (a race's activity, and how a race is decided)
const ACTIVITY_SYMBOLS = {
    win: 'trophy', title: 'crown', debut: 'star', team: 'arrow.left.arrow.right', podium: 'medal', pole: 'flag',
    season: 'calendar', race: 'flag.checkered', pace: 'speedometer', push: 'gauge.with.dots.needle.67percent',
    traffic: 'car.2', pit: 'wrench.and.screwdriver', weather: 'cloud.sun.rain', luck: 'dice'
};

function activityIcon(kind) {
    const badge = el('span', `dc-icon is-${kind}`);
    badge.append(icon(ACTIVITY_SYMBOLS[kind] || ACTIVITY_SYMBOLS.race));
    return badge;
}

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

// When a moment happened: "May 15, 2016", nothing when only the year is known (its heading says), and for
// a race in RS24 "12m ago", "3h ago", then "Yesterday" and the date
function momentDate(item) {
    const [year, month, day] = item.date.slice(0, 10).split('-').map(Number);
    if (item.year_only) return '';           // the year's heading says it already
    if (item.date.length > 10) {
        const then = new Date(item.date);
        const minutes = Math.floor((Date.now() - then) / 60000);
        if (minutes < 1) return 'Just now';
        if (minutes < 60) return `${minutes}m ago`;
        if (minutes < 24 * 60) return `${Math.floor(minutes / 60)}h ago`;
        if (minutes < 48 * 60) return 'Yesterday';
    }
    return `${MONTHS[month - 1]} ${day}, ${year}`;
}

// A race run in RS24, as a moment: won it, a podium, or where they finished
function raceMoment(race) {
    // a race with a title goes by it ("Won the Italian Grand Prix"), and says where under it
    const where = race.name ? ` the ${race.name}` : race.track ? ` at ${race.track}` : '';
    const details = [race.name ? race.track : '', race.mode, race.laps ? `${race.laps} laps` : '',
        race.running > 1 ? `${ordinal(race.running)} running` : '', race.led ? `led ${race.led}` : '',
        race.fastest ? 'fastest lap' : '', race.gained ? `+${race.gained} places` : ''].filter(Boolean).join(' · ');
    const kind = race.place === 1 ? 'win' : race.place <= 3 ? 'podium' : 'race';
    const title = race.place === 1 ? `Won${where}` : `P${race.place}${race.name ? ' in' : ''}${where}`;
    return { date: race.date, kind, title, text: details };
}

// The activity: newest first, a heading for each year, each moment like a post
function activityList(moments) {
    const list = el('ol', 'dc-activity');
    let year = null;
    moments.forEach(item => {
        const itemYear = item.date.slice(0, 4);
        if (itemYear !== year) {
            year = itemYear;
            list.append(el('li', 'dc-year', year));
        }
        const row = el('li', `dc-moment is-${item.kind}`);
        if (item.driver) {
            row.dataset.driver = item.driver;      // their card opens on a tap
            row.classList.add('is-link');
        }
        const body = el('div', 'dc-moment-body');
        const head = el('p', 'dc-moment-head');
        const title = el('span', 'dc-moment-title', item.title);
        if (item.badge) title.append(el('span', 'dc-moment-badge', item.badge));
        head.append(title, el('span', 'dc-moment-date', momentDate(item)));
        body.append(head);
        if (item.text) body.append(el('p', 'dc-moment-text', item.text));
        row.append(activityIcon(item.kind), body);
        // a row that opens someone's card says so, like a row in Settings: a chevron at its end
        if (item.driver) row.append(icon('chevron.forward', 'dc-moment-chevron'));
        list.append(row);
    });
    return list;
}

// A name's initials, for a driver with no photo yet: "Kimi Antonelli" is KA
function initialsOf(name) {
    const words = String(name).split(/\s+/).filter(word => word && !SUFFIXES.has(word.toLowerCase()));
    return (words.length > 1 ? words[0][0] + surname(name)[0] : (words[0] || '?')[0]).toUpperCase();
}

// A country's flag, as a small image (frontend/static/images/flags, from its two letters)
function flagImage(flag, country = '') {
    const code = [...String(flag || '')].map(ch => String.fromCharCode(ch.codePointAt(0) - 0x1F1E6 + 65)).join('');
    const image = document.createElement('img');
    image.className = 'flag';
    image.alt = country || code;
    image.title = country || code;
    image.src = `/static/images/flags/${code.toLowerCase()}.svg`;
    image.decoding = 'async';
    return image;
}

// A name with its flag in front, as nodes (just the text when there's no flag)
function withFlag(flag, text) {
    return flag ? [flagImage(flag, countryOfFlag(flag)), document.createTextNode(text)] : [document.createTextNode(text)];
}

// A bento of pages, like a widget with more than one screen: each page one big tile for what it's
// about and up to four small ones for the rest. A click, or Return, turns the page; dots under
// it say which, and the page showing is kept from one driver to the next. A page is
// { name, hero: [label, value, small, ...nodes under it], tiles: [[label, value, small]] }.
const bentoPage = {};
function bentoOf(key, pages) {
    const box = el('div', 'dc-bento');
    const tile = ([label, value, small, ...under], kind = '') => {
        // a unit after a number is the small part ("274 pts" is 274, then "pts")
        const unit = !small && /^(\S+) (pts|laps|races|km|mph|s)$/.exec(String(value));
        if (unit) [value, small] = [unit[1], ` ${unit[2]}`];
        const item = el('div', `dc-tile${kind ? ` ${kind}` : ''}`);
        const figure = el('span', 'dc-tile-value', String(value));
        if (small) figure.append(el('span', 'dc-tile-small', small));
        item.append(figure, el('span', 'dc-tile-label', label), ...under);
        return item;
    };
    const sheets = pages.map(page => {
        const sheet = el('div', `dc-bento-page has-${page.tiles.length}`);
        sheet.append(tile(page.hero, 'is-hero'), ...page.tiles.map(row => tile(row)));
        return sheet;
    });
    box.append(...sheets);
    if (pages.length < 2) return box;
    box.classList.add('is-paged');
    box.tabIndex = 0;
    box.setAttribute('role', 'button');
    const dots = el('div', 'bento-dots');
    pages.forEach(() => dots.append(el('span')));
    box.append(dots);
    const show = index => {
        bentoPage[key] = index;
        sheets.forEach((sheet, at) => {
            sheet.hidden = at !== index;
            dots.children[at].className = at === index ? 'is-on' : '';
        });
        const next = pages[(index + 1) % pages.length].name;
        box.title = `${pages[index].name} · click for ${next}`;
        box.setAttribute('aria-label', `${pages[index].name}, page ${index + 1} of ${pages.length}. Next: ${next}`);
    };
    const turn = () => {
        show((bentoPage[key] + 1) % pages.length);
        box.classList.remove('is-turning');
        void box.offsetWidth;                       // so the turn plays again
        box.classList.add('is-turning');
    };
    box.addEventListener('click', turn);
    box.addEventListener('keydown', event => {
        if (event.key === 'Enter' || event.key === ' ') {
            event.preventDefault();
            turn();
        }
    });
    show(Math.min(bentoPage[key] || 0, pages.length - 1));
    return box;
}

// Someone's record in RS24: where they stand (their place on the leaderboard big, then the rating
// and the totals), and how they race (the average finish with the last five, then what they did on track)
function recordBento(career) {
    const number = value => Number(value).toLocaleString('en-US');
    const last = career.last || [];
    const form = el('div', 'dc-form');
    last.forEach(place => form.append(el('span', place === 1 ? 'is-win' : place <= 3 ? 'is-podium' : '', `P${place}`)));
    const note = el('span', 'dc-tile-note', `${last.length > 1 ? `Last ${last.length} · ` : ''}best P${career.best}`);
    return bentoOf('rs24', [
        { name: 'Standing',
          hero: career.rank ? ['Leaderboard', career.rank, `/${career.of}`] : ['Rating', number(career.rating)],
          tiles: [career.rank && career.rated ? ['Rating', number(career.rating)] : ['Best finish', `P${career.best}`],
                  ['Races', number(career.races)], ['Wins', number(career.wins)], ['Podiums', number(career.podiums)]] },
        { name: 'Racing',
          hero: ['Avg finish', `P${career.average}`, '', ...(last.length ? [form] : []), note],
          tiles: [['Points a race', career.per_race], ['Places gained', career.gained > 0 ? `+${number(career.gained)}` : number(career.gained)],
                  ['Laps led', number(career.led)], ['Fastest laps', number(career.fastest)]] }
    ]);
}

// A real season's (or a legend's career's) figures the same way: the first five as they come, the
// first of them big; then the rest, the average finish big if it's among them. A figure too long
// for a tile (a legend's title years) is a line under the bento.
function careerBento(rows) {
    const short = rows.filter(([, value]) => String(value).length <= 9);
    const long = rows.filter(row => !short.includes(row));
    const first = short.slice(0, 5);
    const rest = short.slice(5);
    const lead = rest.find(([label]) => label === 'Average finish') || rest[0];
    const pages = [{ name: 'Results', hero: first[0], tiles: first.slice(1) }];
    if (rest.length) pages.push({ name: 'Racing', hero: lead, tiles: rest.filter(row => row !== lead) });
    const parts = [bentoOf('career', pages)];
    if (long.length) {
        const more = el('dl', 'dc-more');
        long.forEach(([label, value]) => {
            const row = el('div', 'dc-row');
            row.append(el('dt', '', label), el('dd', '', value));
            more.append(row);
        });
        parts.push(more);
    }
    return parts;
}

function statBlock(rows, tileLabels) {
    const block = el('div', 'dc-stats');
    const tiles = el('div', 'dc-tiles');
    const more = el('dl', 'dc-more');
    // a figure can carry a small grey part after it ("#14", "of 35"), like a score's place; a
    // unit after a number is that small part too ("274 pts" is 274, then "pts")
    rows.forEach(([label, value, small]) => {
        const unit = !small && /^(\S+) (pts|laps|races|km|mph|s)$/.exec(String(value));
        if (unit) [value, small] = [unit[1], unit[2]];
        if (tileLabels.includes(label)) {
            const tile = el('div', 'dc-tile');
            const figure = el('span', 'dc-tile-value', value);
            if (small) figure.append(el('span', 'dc-tile-small', ` ${small}`));
            tile.append(figure, el('span', 'dc-tile-label', label));
            tiles.append(tile);
        } else {
            const row = el('div', 'dc-row');
            row.append(el('dt', '', label), el('dd', '', small ? `${value} ${small}` : value));
            more.append(row);
        }
    });
    if (tiles.childElementCount) block.append(tiles);
    if (more.childElementCount) block.append(more);
    return block;
}

// The activity under a heading, or a line saying there's none yet
function activityParts(moments, empty) {
    return [el('h3', 'dc-heading', 'Activity'), moments.length ? activityList(moments) : el('p', 'dc-empty', empty)];
}

// The three ratings, each with its own color; a card shows only the ones that passed for its
// series ("keys": Formula 1's are pace and qualifying)
const RATINGS = [['pace', 'Pace'], ['passing', 'Passing'], ['defending', 'Defending']];
const RATING_NAMES = { pace: 'Pace', passing: 'Passing', defending: 'Defending', qualifying: 'Qualifying', car: 'Car', driver: 'Driver' };
const ratingKeys = numbers => numbers.keys || RATINGS.map(([key]) => key);
const ordinal = n => `${n}${[, 'st', 'nd', 'rd'][(n % 100 >> 3 ^ 1) && n % 10] || 'th'}`;
const seconds = value => `${value.toFixed(2)} s`;
const SCALE = [40, 100];                                  // the scores' scale on the gauges and the strips
const along = score => Math.max(0, Math.min(1, (score - SCALE[0]) / (SCALE[1] - SCALE[0])));
const median = list => list.length ? list[Math.floor(list.length / 2)] : null;

// The ratings as one shape, like a footballer's card radar, for three or more of them: the
// first at the top and the rest round the circle, on the 40–100 scale. Rings at 60, 70, 80 and
// 90, unlabelled (each corner gives its score); the field's average faint; the driver's own
// shape washed in the ratings' colors, with each score at its point. A click opens the Ratings tab.
let radarCount = 0;       // each radar's own gradient id
function ratingRadar(numbers) {
    const keys = ratingKeys(numbers);
    const box = el('button', 'dc-radar');
    box.type = 'button';
    box.title = 'The ratings the race runs this driver with; the faint outline is the field\'s average';
    const cx = 130, cy = 104, R = 74;
    const angleOf = index => -Math.PI / 2 + (index / keys.length) * Math.PI * 2;
    const at = (index, share) => [cx + R * share * Math.cos(angleOf(index)), cy + R * share * Math.sin(angleOf(index))];
    const shape = shares => keys.map((key, i) => at(i, shares[key]).map(value => value.toFixed(1)).join(',')).join(' ');
    const average = key => {
        const field = (numbers.field || {})[key] || [];
        return field.length ? field.reduce((sum, value) => sum + value, 0) / field.length : null;
    };
    let grid = '';
    [60, 70, 80, 90, 100].forEach(level => {
        const share = along(level);
        grid += `<polygon class="dc-radar-ring${level === 100 ? ' is-outer' : ''}" points="${shape(Object.fromEntries(keys.map(key => [key, share])))}"/>`;
    });
    keys.forEach((key, i) => {
        const [x, y] = at(i, 1);
        grid += `<line class="dc-radar-axis" x1="${cx}" y1="${cy}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}"/>`;
    });
    const averages = Object.fromEntries(keys.map(key => [key, average(key)]));
    const field = keys.every(key => averages[key] !== null)
        ? `<polygon class="dc-radar-field" points="${shape(Object.fromEntries(keys.map(key => [key, along(averages[key])])))}"/>` : '';
    const own = Object.fromEntries(keys.map(key => [key, along(numbers[key].score)]));
    const dots = keys.map((key, i) => {
        const [x, y] = at(i, own[key]);
        return `<circle class="dc-radar-dot is-${key}" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="3.5"/>`;
    }).join('');
    // each corner's name and score (with its place in the field), centred above the top corner
    // and under the others, so the labels stay inside a narrow card
    const labels = keys.map((key, i) => {
        const [x, y] = at(i, 1);
        const top = Math.sin(angleOf(i)) < -0.5;
        const nameY = top ? y - 22 : y + 16, scoreY = top ? y - 8 : y + 31;
        return `<text class="dc-radar-name is-${key}" x="${x.toFixed(1)}" y="${nameY.toFixed(1)}" text-anchor="middle">${RATING_NAMES[key]}</text>`
            + `<text class="dc-radar-score" x="${x.toFixed(1)}" y="${scoreY.toFixed(1)}" text-anchor="middle">${numbers[key].score}`
            + `<tspan class="dc-radar-rank"> ${ordinal(numbers[key].rank)}</tspan></text>`;
    }).join('');
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('viewBox', '0 -6 260 186');
    svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', keys.map(key => `${RATING_NAMES[key]} ${numbers[key].score}`).join(', '));
    // the shape washed in its ratings' colors, corner to corner (the colors are the stylesheet's)
    const fill = `dc-radar-fill-${++radarCount}`;
    const stops = keys.map((key, i) => `<stop class="dc-radar-stop is-${key}" offset="${keys.length > 1 ? i / (keys.length - 1) : 0}"/>`).join('');
    svg.innerHTML = `<defs><linearGradient id="${fill}" x1="0" y1="0" x2="1" y2="1">${stops}</linearGradient></defs>`
        + grid + field + `<polygon class="dc-radar-shape" points="${shape(own)}" fill="url(#${fill})"/>` + dots + labels;
    box.append(svg);
    const legend = el('p', 'dc-radar-legend');
    legend.append(el('span', 'dc-radar-key is-own', 'This driver'), el('span', 'dc-radar-key is-field', 'Field average'));
    box.append(legend);
    return box;
}

// Where a score sits in the field: a hairline for every AI driver, the field's range shaded,
// and this driver's marker, on the gauges' scale
function ratingStrip(key, rating, field) {
    const strip = el('div', `dc-strip is-${key}`);
    const track = el('span', 'dc-strip-track');
    strip.append(track);
    if (field && field.length) {
        const range = el('span', 'dc-strip-range');
        range.style.left = `${along(field[0]) * 100}%`;
        range.style.width = `${(along(field[field.length - 1]) - along(field[0])) * 100}%`;
        strip.append(range);
        field.forEach(score => {
            const tick = el('i', 'dc-strip-tick');
            tick.style.left = `${along(score) * 100}%`;
            strip.append(tick);
        });
    }
    const mark = el('b', 'dc-strip-mark');
    mark.style.left = `${along(rating.score) * 100}%`;
    strip.append(mark);
    const scale = el('div', 'dc-strip-scale');
    scale.append(el('span', '', SCALE[0]), el('span', '', field && field.length ? `field middle ${median(field)}` : ''), el('span', '', SCALE[1]));
    return [strip, scale];
}

// The Ratings tab: each rating's score, where it sits in the field, the engine's numbers and
// what they're worth in seconds; then what else decides a race in RS24
function ratingParts(numbers, player) {
    const group = el('div', 'dc-ratings');
    // NASCAR mode's Cup model: passing and defending as time within a second of the car ahead
    const cup = numbers.cup;
    const plus = value => (value > 0 ? `+${seconds(value)}` : value < 0 ? `−${seconds(-value)}` : seconds(0));
    // every figure is seconds on the reference lap (none of the engine's own numbers)
    const specs = {
        pace: [['Off the quickest', numbers.pace.gap ? `+${seconds(numbers.pace.gap)}/lap` : '0.00 s/lap'],
            ['Field, best–worst', `${numbers.pace.best.toFixed(2)}–${seconds(numbers.pace.worst)}/lap`],
            ['Form on the day', numbers.form === null ? 'none' : `costs up to ${seconds(numbers.form)}/lap`]],
        // (a Formula 1 card has no passing or defending: they didn't pass for Formula 1)
        passing: numbers.passing && [['Lost, stuck behind', `≤ ${seconds(numbers.passing.lost)}/lap`],
            ['Field, best–worst', `${numbers.passing.best.toFixed(2)}–${seconds(numbers.passing.worst)}/lap`]],
        defending: numbers.defending && [['Costs a passer', `≤ ${seconds(numbers.defending.costs)}/lap`],
            ['Field, best–worst', `${numbers.defending.best.toFixed(2)}–${seconds(numbers.defending.worst)}/lap`]]
    };
    // Formula 1 mode's model: pace and qualifying, each against the 2026 field and the teammate
    const f1 = numbers.f1;
    const teammate = value => (value === null || value === undefined ? null : `${plus(value)}/lap`);
    if (f1) {
        specs.pace[2] = ['Form on the day', numbers.form === null ? 'none' : `± ${seconds(numbers.form)}/lap, one SD`];
        if (teammate(numbers.pace.teammate)) specs.pace.splice(1, 0, ['Against the teammate', teammate(numbers.pace.teammate)]);
        specs.qualifying = [['Off the quickest', numbers.qualifying.gap ? `+${seconds(numbers.qualifying.gap)}/lap` : '0.00 s/lap'],
            ['Field, best–worst', `${numbers.qualifying.best.toFixed(2)}–${seconds(numbers.qualifying.worst)}/lap`]];
        if (teammate(numbers.qualifying.teammate)) specs.qualifying.splice(1, 0, ['Against the teammate', teammate(numbers.qualifying.teammate)]);
        // race pace in its two parts: the car (the team's pace) and the driver (against his teammate)
        specs.car = [['Off the quickest team', numbers.car.gap ? `+${seconds(numbers.car.gap)}/lap` : '0.00 s/lap'],
            ['Field, best–worst', `0.00–${seconds(numbers.car.worst - numbers.car.best)}/lap`]];
        specs.driver = [['Against the teammate', `${plus(numbers.driver.teammate)}/lap`],
            ['Field, best–worst', `${plus(numbers.driver.best)} to ${plus(numbers.driver.worst)}/lap`],
            ['Race pace, car and driver', `${numbers.pace.score}, ${ordinal(numbers.pace.rank)} of ${numbers.pace.of}`],
            ['Form on the day', numbers.form === null ? 'none' : `± ${seconds(numbers.form)}/lap, one SD`]];
    }
    if (cup) {
        specs.pace[2] = ['Form on the day', numbers.form === null ? 'none' : `± ${seconds(numbers.form)}/lap, one SD`];
        specs.passing = [[`Gained within ${cup.gap} s`, `${plus(numbers.passing.gain)}/lap`],
            ['Field, best–worst', `${plus(numbers.passing.best)} to ${plus(numbers.passing.worst)}/lap`]];
        specs.defending = [['Costs a passer', `${plus(numbers.defending.holds)}/lap`],
            ['Field, best–worst', `${plus(numbers.defending.best)} to ${plus(numbers.defending.worst)}/lap`]];
    }
    const words = {
        pace: player ? 'A player\'s car starts from the quickest base lap, with form on the day like every driver: the race is won on strategy.'
            : 'Every lap starts from the base lap; tires, push level and weather move it from there.',
        passing: 'How much time is lost each lap stuck within reach of an average defender. Lower is better.',
        defending: 'How much time an average passer loses each lap stuck behind them. Higher is better.'
    };
    if (cup) {
        words.pace = player ? `In NASCAR a player's car is the middle of the ${cup.season} field.`
            : `From the driver's ${cup.season} laps: every lap starts from the base lap; tires, push level and weather move it from there.`;
        words.passing = cup.skill_pct
            ? `Within ${cup.gap} s of the car ahead, time gained each lap on an average defender: ${cup.skill_pct}% of a lap for each standard deviation of passing over the defending ahead, set so the spread of places gained per green lap matches the real one.`
            : 'Places gained per green lap, against what pace and running position give. Descriptive: it doesn\'t change how a race runs.';
        words.defending = cup.skill_pct
            ? `Within ${cup.gap} s, what an average passer loses each lap behind this driver. Higher is better.`
            : 'Places lost per green lap, against what pace and running position give. Descriptive: it doesn\'t change how a race runs.';
    }
    if (f1) {
        words.pace = player ? `In Formula 1 a player's car is the middle of the ${f1.season} field.`
            : `From the ${f1.season} laps through the ${f1.through}: the team's race pace, plus the driver's gap to his teammate. Every lap starts from the base lap; tires, push level and weather move it from there.`;
        words.qualifying = `The team's pace plus the driver's one-lap gap to his teammate in qualifying. It sets the grid, give or take ${f1.qualifying_pct.toFixed(2)}% of a lap, as ${f1.season}'s grids strayed.`;
        words.car = player ? `In Formula 1 a player's car is the middle of the ${f1.season} field.`
            : `The team's race pace from the ${f1.season} laps through the ${f1.through}, the same for both its drivers.`;
        words.driver = player ? `A player drives like the middle of the ${f1.season} field: the race is won on strategy.`
            : 'How much quicker or slower he is than his teammate in the same car. Car and driver together are his race pace: every lap starts from it; tires, push level and weather move it from there.';
    }
    // each rating a compact row (name, place, score, where it sits in the field) that opens on a
    // click to its figures and what it means
    ratingKeys(numbers).forEach(key => {
        const label = RATING_NAMES[key];
        const rating = numbers[key];
        const row = el('div', `dc-rating is-${key}`);
        const head = el('button', 'dc-rating-head');
        head.type = 'button';
        head.setAttribute('aria-expanded', 'false');
        const title = el('div', 'dc-rating-title');
        title.append(el('span', 'dc-rating-name', label), el('span', 'dc-rating-rank', `${ordinal(rating.rank)} of ${rating.of}`));
        head.append(title, el('span', 'dc-rating-score', rating.score));
        const spec = el('dl', 'dc-spec');
        specs[key].forEach(([name, value]) => {
            const item = el('div');
            item.append(el('dt', '', name), el('dd', '', value));
            spec.append(item);
        });
        const more = el('div', 'dc-rating-more');
        more.hidden = true;
        more.append(spec, el('p', 'dc-rating-text', words[key]));
        head.addEventListener('click', () => {
            more.hidden = !more.hidden;
            head.setAttribute('aria-expanded', String(!more.hidden));
        });
        row.append(head, ...ratingStrip(key, rating, (numbers.field || {})[key]), more);
        group.append(row);
    });
    const note = el('p', 'dc-note', `Scores out of 99, in seconds on a ${numbers.reference_lap}-second lap. Time off the quickest or lost behind someone: less is better. `
        + 'Time gained, or what a defender costs a passer: more is better.');

    const race = numbers.race;
    const how = el('ol', 'dc-activity dc-how');
    (f1 ? [
        ['pace', 'Pace', `Each lap starts from the base lap and slows as the tires wear: ${f1.tire_pct.toFixed(2)}% of a lap every 10 laps on a set, as the ${f1.season} cars lost. New tires at a stop bring it back.`],
        ['push', 'Push', `Flat out is ${seconds(race.push)} a lap quicker than the middle level, and wears the tires ${race.push_wear}% faster.`],
        ['traffic', 'Traffic', `Within ${f1.gap} s of the car ahead, a car loses a random bit of time each lap. In Formula 1 passing and defending aren't stable enough to rate, so every car races with the field's middle.`],
        ['pit', 'Pit stops', 'A stop costs what it did at this circuit in real races, less behind the safety car or the virtual one.'],
        ['weather', 'Weather', 'Rain slows everyone, some cars a little more than others, and changes how fast the tires go.'],
        ['luck', 'Luck', `Qualifying sets the grid. Every driver's form on the day is drawn, the players' too. The safety car comes out about ${f1.sc_per_100_laps} times every 100 green laps and the virtual one ${f1.vsc_per_100_laps}, and a car retires about ${f1.retire_per_100_laps_pct}% of the time every 100 laps, ${f1.crash_share_pct}% of them crashes, as in the races so far.`]
    ] : cup ? [
        ['pace', 'Pace', `Each lap starts from the base lap and slows as the tires wear: ${cup.tire_pct.toFixed(2)}% of a lap every 10 laps on a set, as the ${cup.season} cars lost on ovals. New tires at a stop bring it back.`],
        ['push', 'Push', cup.ladder ? 'The five push levels are set at each track so they all take the same time over a race: harder is quicker a lap, but wears the tires faster and stops more.'
            : `Flat out is ${seconds(race.push)} a lap quicker than the middle level, and wears the tires ${race.push_wear}% faster.`],
        ['traffic', 'Traffic', `Within ${cup.gap} s of another car, laps go as they did in 2025: a slower car ahead costs a little, a quicker car ahead or a car close behind makes a lap quicker. ${cup.skill_pct ? 'Passing against the defending ahead adds or takes time on top.' : 'Passing and defending are measured, but don\'t change the race.'}`],
        ['pit', 'Pit stops', 'A stop costs time, less behind the caution. Run out of tires or fuel and the stop is forced, and costs more.'],
        ['weather', 'Weather', 'Rain slows everyone, some cars a little more than others, and changes how fast the tires go.'],
        ['luck', 'Luck', `Qualifying sets the grid: each car's pace that day, give or take ${cup.qualifying_pct.toFixed(2)}% of a lap, as ${cup.season}'s grids strayed. Every driver's form on the day is drawn, the players' too. Wrecks come at ${cup.season}'s rates, about ${cup.wrecks_per_100_laps} every 100 green laps on an oval, and a car caught in one is out of the race ${cup.retire_in_wreck_pct}% of the time.`]
    ] : [['pace', 'Pace', 'Each lap starts from the base lap and slows as the tires wear. New tires at a stop bring it back.'],
        ['push', 'Push', `Flat out is ${seconds(race.push)} a lap quicker than the middle level, and wears the tires ${race.push_wear}% faster.`],
        ['traffic', 'Traffic', `Within ${race.gap} s of the car ahead, a car loses a random bit of time each lap. Passing, the defending ahead and pushing harder decide how much.`],
        ['pit', 'Pit stops', 'A stop costs time, less behind the safety car. Run out of tires or fuel and the stop is forced, and costs more.'],
        ['weather', 'Weather', 'Rain slows everyone, some cars a little more than others, and changes how fast the tires go.'],
        ['luck', 'Luck', `The grid is drawn, so is every driver's form on the day, and about ${race.crash}% of laps bring a crash and the safety car; a car that crashes is often out of the race, and now and then one breaks down.`]
    ]).forEach(([kind, title, text]) => {
        const row = el('li', `dc-moment is-${kind}`);
        const body = el('div', 'dc-moment-body');
        const head = el('p', 'dc-moment-head');
        head.append(el('span', 'dc-moment-title', title));
        body.append(head, el('p', 'dc-moment-text', text));
        row.append(activityIcon(kind), body);
        how.append(row);
    });
    return [group, note, el('h3', 'dc-heading', 'How a race is decided'), how];
}

// The card's two panes (the back button goes above them)
function driverCardBody(card, extra = {}) {
    // the hero: the portrait in a circle, the name, where they're from, and pills
    const hero = el('header', 'dc-hero');
    if (card.number !== null && card.number !== undefined) hero.append(el('span', 'dc-watermark', String(card.number)));
    const photo = el('div', 'dc-photo');
    const picture = extra.picture || card.picture;
    if (card.portrait) {
        const image = el('img');
        image.src = card.portrait.url;
        image.alt = card.name;
        image.style.objectPosition = card.portrait.focus || '50% 25%';
        if (card.portrait.zoom) {
            image.style.transform = `scale(${card.portrait.zoom})`;
            image.style.transformOrigin = card.portrait.origin || '50% 30%';
        }
        photo.append(image);
        // the photographer and the licence, there for whoever points at the photo (none for a picture of your own)
        if (!card.portrait.own) {
            photo.title = `${card.portrait.shows ? `${card.portrait.shows}. ` : ''}Photo: ${card.portrait.author}, ${card.portrait.license}, Wikimedia Commons`;
        }
    } else if (picture) {
        photo.style.backgroundImage = profileUrl(picture);
    } else {
        // no photo yet: a plain circle with the initials (the big number beside it is the car's)
        photo.classList.add('is-initials');
        photo.textContent = initialsOf(card.name);
    }
    const { first, last } = splitName(card.name);
    const name = el('h2', 'dc-name');
    name.append(el('span', 'dc-first', first), el('span', 'dc-last', last));
    const country = card.country || countryOfFlag(card.flag);
    // where they're from, once: the hometown where it's known, else the country; then the age
    // (a legend who has died: their years instead)
    const lived = card.died && card.born ? `${card.born.slice(0, 4)}–${card.died.slice(0, 4)}` : '';
    const from = (card.home && card.home.place) || country;
    const meta = el('p', 'dc-meta');
    if (card.flag) meta.append(flagImage(card.flag, country));
    const words = [from, lived || (card.age ? `Age ${card.age}` : '')].filter(Boolean).join('  ·  ');
    if (words) meta.append(words);
    const chips = el('div', 'dc-chips');
    if (card.team) chips.append(el('span', 'dc-chip', card.team));
    if (card.series) chips.append(el('span', 'dc-chip is-quiet', card.series));
    hero.append(photo, name);
    if (meta.childNodes.length) hero.append(meta);
    if (chips.childElementCount) hero.append(chips);

    // Three tabs: the record in RS24 (first, and open), the ratings the race runs them with,
    // and their career (a real driver's, with their 2024 season's figures, or a film driver's
    // on screen). A player has only the first two.
    const sides = [];
    const career = card.career;
    // the figures live in the tabs, so the left side is who they are and their ratings
    const legend = card.kind === 'legend';
    sides.push({ key: 'rs24', label: 'RS24', parts: () => [
        career ? recordBento(career) : el('p', 'dc-empty', 'No finished races yet. Every race finished adds to this.'),
        ...activityParts(career ? (career.history || []).map(raceMoment) : [], 'Races run from now on show up here, newest first.')] });
    if (card.ratings) sides.push({ key: 'ratings', label: 'Ratings', parts: () => ratingParts(card.ratings, card.kind === 'player') });
    if (card.season) {
        // a legend's whole career, or a driver's season
        const heading = legend && card.seasons ? `Formula 1, ${card.seasons[0]}–${card.seasons[1]}` : `${card.season_year} season`;
        sides.push({ key: 'real', label: 'Career', parts: () => [el('h3', 'dc-heading is-first', heading),
            ...careerBento(card.season), ...activityParts(card.activity || [], 'Nothing to show yet.')] });
    } else if (card.screen) {
        // a film driver's career is the one on screen: just the moments
        sides.push({ key: 'real', label: 'Career', parts: () => activityParts(card.activity || [], 'Nothing to show yet.') });
    }

    const views = sides.map(side => {
        const view = el('section', `dc-side is-${side.key}`);
        view.append(...side.parts());
        return view;
    });
    let bar = null;
    let showSide = () => {};
    if (sides.length > 1) {
        // a segmented control above the records
        bar = el('div', 'dc-switch-bar');
        const toggle = el('div', 'mini-switch dc-switch');
        toggle.setAttribute('role', 'tablist');
        showSide = index => {
            toggle.querySelectorAll('.mini-option').forEach((other, i) => other.setAttribute('aria-pressed', String(i === index)));
            views.forEach((view, i) => { view.hidden = i !== index; });
        };
        sides.forEach((side, index) => {
            const option = el('button', 'mini-option', side.label);
            option.type = 'button';
            option.setAttribute('role', 'tab');
            option.setAttribute('aria-pressed', String(index === 0));
            option.addEventListener('click', () => showSide(index));
            toggle.append(option);
        });
        bar.append(toggle);
    }
    views.forEach((view, index) => { view.hidden = index !== 0; });
    const split = el('div', 'dc-split');
    const left = el('div', 'dc-split-left');
    left.append(hero);
    // the ratings as one radar (a Formula 1 card: car, driver and qualifying); a click opens the Ratings tab
    if (card.ratings) {
        const radar = ratingRadar(card.ratings);
        radar.addEventListener('click', () => showSide(sides.findIndex(side => side.key === 'ratings')));
        left.append(radar);
    }
    const right = el('div', 'dc-split-right');
    if (bar) right.append(bar);
    const scroll = el('div', 'dc-split-scroll');
    scroll.append(...views);
    right.append(scroll);
    split.append(left, right);
    return split;
}

// A track's card (the Leaderboard tab's globe), laid out like a driver's: the place on the left,
// its photo, name and outline; on the right, RS24's races there and, at a real track, who has
// won there in real life, the winners who race in RS24 marked and a tap away
function trackCardBody(track) {
    const hero = el('header', 'dc-hero tc-hero');
    const photo = el('div', 'tc-photo');
    if (track.photo) photo.style.backgroundImage = `url("${track.photo}")`;
    const name = el('h2', 'dc-name');
    name.append(el('span', 'dc-first', track.name !== track.short ? track.name : ''), el('span', 'dc-last', track.short));
    const chips = el('div', 'dc-chips');
    chips.append(el('span', 'dc-chip', track.series));
    if (track.night) chips.append(el('span', 'dc-chip is-quiet', 'Night race'));
    if (!track.real_track) chips.append(el('span', 'dc-chip is-quiet', 'Made for RS24'));
    // the length of a lap, said as people say it: "6.2 km lap" (the official 6.201 read like six
    // thousand), "0.533 mi lap" (a short oval's own number)
    const lap = track.length && lengthText(track.length).replace(/^(\d+\.\d+) km$/, (whole, km) => `${Number(km).toFixed(1)} km`);
    hero.append(photo, name, el('p', 'dc-meta', [track.location, lap && `${lap} lap`].filter(Boolean).join('  ·  ')), chips);

    // RS24: the races finished here, who has won most, how the players have done
    const record = track.rs24;
    const rs24 = () => {
        if (!record.races) {
            return [el('p', 'dc-empty', 'No RS24 race has finished here yet. Pick it on the track list for your next race.')];
        }
        const top = record.most_wins[0];
        const most = record.most_wins.filter(line => line.wins === top.wins).map(line => line.name);
        const best = Object.values(record.players).map(line => line.best);
        const parts = [statBlock([['Races', String(record.races)], ['Winners', String(new Set(record.winners.map(race => race.winner).filter(Boolean)).size)],
            ['Most wins', String(top.wins)], ["Players' best", best.length ? `P${Math.min(...best)}` : '–'],
            [most.length > 1 ? 'Won most, level' : 'Won most', most.join(', ')], ['Last winner', record.winners[0].winner || '–']],
            ['Races', 'Winners', 'Most wins', "Players' best"])];
        const players = Object.values(record.players);
        if (players.length) {
            parts.push(el('h3', 'dc-heading', 'Players here'));
            parts.push(statBlock(players.map(line => [line.name, [`${line.races} race${line.races === 1 ? '' : 's'}`,
                `${line.wins} win${line.wins === 1 ? '' : 's'}`, `best P${line.best}`, `avg P${line.average}`].join(' · ')]), []));
        }
        parts.push(el('h3', 'dc-heading', 'Winners'));
        parts.push(activityList(record.winners.filter(race => race.winner).map(race => ({
            date: race.date, kind: 'win', title: race.winner, driver: race.winner,
            badge: race.winner_player ? 'Player' : '',
            text: [race.name ? `${race.name}${race.running > 1 ? ` (${ordinal(race.running)} running)` : ''}` : '',
                race.mode, race.laps ? `${race.laps} laps` : '', race.podium.length > 1 ? `then ${race.podium.slice(1).join(', ')}` : '',
                race.fastest ? `fastest lap ${race.fastest}` : ''].filter(Boolean).join(' · ')
        }))));
        return parts;
    };

    // Real life: a block for each series that races here, newest winners first
    const SHOWN = 12;
    const real = () => track.real.flatMap((block, index) => {
        const top = block.most_wins[0];
        const most = block.most_wins.filter(line => line.wins === top.wins).map(line => line.name);
        const span = block.first === block.last ? String(block.first) : `${block.first}–${block.last}`;
        const moments = block.winners.map(race => ({
            date: race.date, kind: 'win', title: race.winner, driver: race.rs24 || undefined,   // a › if they race in RS24
            text: [race.race, race.team].filter(Boolean).join(' · ')
        }));
        const list = el('div', 'tc-winners');
        const showSome = count => list.replaceChildren(activityList(moments.slice(0, count)));
        showSome(SHOWN);
        const parts = [el('h3', `dc-heading${index === 0 ? ' is-first' : ''}`, `${block.series} · ${span}`),
            statBlock([['Races', String(block.races)], ['Most wins', String(top.wins)], ['First race', String(block.first)],
                ['Last race', String(block.last)], [most.length > 1 ? 'Won most, level' : 'Won most', most.join(', ')],
                ['Last winner', block.winners[0].winner]], ['Races', 'Most wins', 'First race', 'Last race']), list];
        if (moments.length > SHOWN) {
            const more = el('button', 'tc-more', `Show all ${moments.length}`);
            more.type = 'button';
            more.addEventListener('click', () => { showSome(moments.length); more.remove(); });
            parts.push(more);
        }
        const note = block.missing ? ` · ${block.missing} race${block.missing === 1 ? '' : 's'} before 2020 missing from its feed` : '';
        parts.push(el('p', 'tc-source', `From ${block.source === 'NASCAR' ? "NASCAR's data feeds" : 'the Jolpica F1 API'}${note}`));
        return parts;
    });

    const sides = [{ key: 'rs24', label: 'RS24', parts: rs24 }];
    if (track.real.length) sides.push({ key: 'real', label: 'Real life', parts: real });
    const views = sides.map(side => {
        const view = el('section', `dc-side is-${side.key}`);
        view.append(...side.parts());
        return view;
    });
    const right = el('div', 'dc-split-right');
    if (sides.length > 1) {
        const bar = el('div', 'dc-switch-bar');
        const toggle = el('div', 'mini-switch dc-switch');
        toggle.setAttribute('role', 'tablist');
        sides.forEach((side, index) => {
            const option = el('button', 'mini-option', side.label);
            option.type = 'button';
            option.setAttribute('role', 'tab');
            option.setAttribute('aria-pressed', String(index === 0));
            option.addEventListener('click', () => {
                toggle.querySelectorAll('.mini-option').forEach((other, i) => other.setAttribute('aria-pressed', String(i === index)));
                views.forEach((view, i) => { view.hidden = i !== index; });
            });
            toggle.append(option);
        });
        bar.append(toggle);
        right.append(bar);
    }
    views.forEach((view, index) => { view.hidden = index !== 0; });
    const scroll = el('div', 'dc-split-scroll');
    scroll.append(...views);
    right.append(scroll);
    const left = el('div', 'dc-split-left');
    left.append(hero, trackMap(track));
    const split = el('div', 'dc-split');
    split.append(left, right);
    return split;
}

// The circuit like the pit wall's map: the outline laid on a ground that tilts away, its grid
// fading toward the horizon, the road glowing, dashes running round it the way the race goes, and
// the start and finish line; framed to the circuit itself, so it fills the space
let trackMapCount = 0;
function trackMap(track) {
    const box = el('div', 'tc-map');
    const [x, y] = track.start;
    const grid = `tc-grid-${++trackMapCount}`;
    const flow = track.direction === 'with' ? 'is-with' : 'is-against';
    box.innerHTML = `<div class="tc-map-stage"><svg viewBox="0 0 400 160" aria-hidden="true">`
        + `<defs><pattern id="${grid}" width="24" height="24" patternUnits="userSpaceOnUse"><path class="tc-map-grid" d="M 24 0 L 0 0 0 24"/></pattern></defs>`
        + `<rect x="-600" y="-600" width="1600" height="1360" fill="url(#${grid})"/>`
        + `<path class="tc-map-glow" d="${track.outline}"/><path class="tc-map-edge" d="${track.outline}"/>`
        + `<path class="tc-map-road" d="${track.outline}"/><path class="tc-map-flow ${flow}" d="${track.outline}"/>`
        + `<circle class="tc-map-start" cx="${x}" cy="${y}" r="7"/></svg></div>`;
    // frame the outline itself (its box in the 400 × 160 drawing), once the card is on screen
    const fit = (tries = 0) => {
        const road = box.querySelector('.tc-map-road');
        if (!box.isConnected || !road.getBBox().width) {
            if (tries < 20) requestAnimationFrame(() => fit(tries + 1));
            return;
        }
        const b = road.getBBox(), pad = Math.max(b.width, b.height) * 0.12;
        box.querySelector('svg').setAttribute('viewBox', `${(b.x - pad).toFixed(1)} ${(b.y - pad).toFixed(1)} ${(b.width + 2 * pad).toFixed(1)} ${(b.height + 2 * pad).toFixed(1)}`);
    };
    requestAnimationFrame(() => fit());
    return box;
}

// Someone's card from the server; for a player being set up, what the page has (number, flag,
// age, team) goes along. Null if it can't be had (a server from before the cards).
async function fetchDriverCard(name, extra = {}) {
    const query = new URLSearchParams({ name });
    ['number', 'flag', 'age', 'team'].forEach(key => {
        if (extra[key] !== undefined && extra[key] !== null && extra[key] !== '') query.set(key, extra[key]);
    });
    try {
        const card = await getJSON(`/api/driver?${query}`);
        return card.error ? null : card;
    } catch (error) {
        console.error(`Couldn't open ${name}'s card:`, error);
        return null;
    }
}

// The card in a box: "‹ Leaderboard" (where it came from) above the two panes
function fillDriverDetail(box, card, extra, backLabel, onBack) {
    const back = el('button', 'dc-back');
    back.type = 'button';
    back.append(icon('chevron.backward'), backLabel);
    back.addEventListener('click', onBack);
    box.replaceChildren(back, driverCardBody(card, extra));
    box.hidden = false;
    fitNames(box);
    return back;
}

// Over the page (the race and finished screens): the same card in a glass of its own. Its back
// button names the panel it was opened from (data-back), else just "Back".
async function openDriverCard(name, extra = {}, opener = null) {
    if (!driverLayer) {
        driverLayer = el('div', 'driver-card-layer');
        driverLayer.hidden = true;
        driverLayer.addEventListener('click', event => {
            if (event.target === driverLayer) closeDriverCard();
        });
        document.addEventListener('keydown', event => {
            if (event.key === 'Escape') closeDriverCard();
        });
        document.body.append(driverLayer);
    }
    driverCardOpener = opener;
    const card = await fetchDriverCard(name, extra);
    if (!card) return;
    const panel = el('article', 'card driver-card dc-detail');
    panel.setAttribute('role', 'dialog');
    panel.setAttribute('aria-modal', 'true');
    panel.setAttribute('aria-label', `${card.name}'s driver card`);
    panel.tabIndex = -1;                  // focus goes to the card (Tab reaches the back button), with no ring on a click
    driverLayer.replaceChildren(panel);
    driverLayer.hidden = false;           // shown before it's filled, so the long names measure their room
    document.body.classList.add('shows-driver-card');
    const label = (opener && opener.closest('[data-back]') || {}).dataset?.back || 'Back';
    fillDriverDetail(panel, card, extra, label, closeDriverCard);
    panel.focus({ preventScroll: true });
}

// Where a page opens a driver in its own glass instead (the home screen's Leaderboard tab):
// given the clicked element, it opens the card and says true, or says false to leave it
let openDriverInPlace = null;

// A name that opens a driver card: data-driver, and for a player their own picture
function linkDriver(element, car) {
    if (!element || !car) return element;
    element.dataset.driver = car.name;
    if (car.ai_or_player && car.ai_or_player !== 3) {
        element.dataset.picture = localStorage.getItem(`player${car.ai_or_player}Picture`) || PROFILE_IMAGES[car.ai_or_player - 1];
    }
    return element;
}

// The driver last opened from a table: their row stays selected, whatever place it moves to
let selectedDriver = null;

function markSelected(target) {
    const row = target.closest('tr');
    if (!row) return;
    selectedDriver = target.dataset.driver;
    row.closest('table').querySelectorAll('tr.is-selected').forEach(other => other.classList.remove('is-selected'));
    row.classList.add('is-selected');
}

// Any name with data-driver opens that driver's card (data-picture: a player's own picture)
document.addEventListener('click', event => {
    const target = event.target.closest('[data-driver]');
    if (!target || event.target.closest('a, input')) return;
    markSelected(target);
    const extra = { picture: target.dataset.picture };
    if (openDriverInPlace && openDriverInPlace(target.dataset.driver, extra, target)) return;
    openDriverCard(target.dataset.driver, extra, target);
});

// Tables: the arrow keys move between rows (each row can take focus), Return or Space opens
// the row's driver
document.addEventListener('keydown', event => {
    const row = event.target instanceof Element && event.target.matches('tr') ? event.target : null;
    if (!row) return;
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
        const next = event.key === 'ArrowDown' ? row.nextElementSibling : row.previousElementSibling;
        if (next) {
            next.tabIndex = 0;
            next.focus();
        }
        event.preventDefault();
    } else if (event.key === 'Enter' || event.key === ' ') {
        const link = row.matches('[data-driver]') ? row : row.querySelector('[data-driver]');
        if (link) {
            link.click();
            event.preventDefault();
        }
    }
});

// Each AI car keeps one team color; the players use their own colors
const TEAM_COLORS = ['#64d2ff', '#ff9f0a', '#30d158', '#bf5af2', '#ffd60a', '#ff375f', '#5e5ce6', '#66d4cf', '#ac8e68'];

function teamColor(car) {
    if (isPlayer(car)) {
        return `var(--player-${car.ai_or_player})`;
    }
    return TEAM_COLORS[car.number % TEAM_COLORS.length];
}

// Timing-screen colors: purple for the race's fastest lap, green for a personal best
function lapColor(car, fastest) {
    if (!car.last_lap) {
        return '';
    }
    if (fastest && fastest.number === car.number && Math.abs(fastest.time - car.last_lap) < 1e-9) {
        return 'is-purple';
    }
    return Math.abs(car.best_lap - car.last_lap) < 1e-9 ? 'is-green' : 'is-yellow';
}

// ---------------------------------------------------------------------------
// The tire diagram: a race car from above, nose to the right, in the player's
// color, with four tires. Each tire's outline and fill take its temperature
// color, and the fill shrinks as the tire wears, like a battery.
// ---------------------------------------------------------------------------

const TIRE_SPOTS = [   // front left, front right, rear left, rear right: x, y, width, height
    [84, 2, 19, 12], [84, 42, 19, 12], [13, 0, 23, 15], [13, 41, 23, 15]
];
const TIRE_NAMES = ['Front left', 'Front right', 'Rear left', 'Rear right'];

function createTireCar(svg) {
    if (!svg) {
        return { set() {} };
    }
    const NS = 'http://www.w3.org/2000/svg';
    const make = (tag, attributes, parent = svg) => {
        const node = document.createElementNS(NS, tag);
        Object.entries(attributes).forEach(([key, value]) => node.setAttribute(key, value));
        parent.appendChild(node);
        return node;
    };
    // Suspension arms out to each wheel, then the body over them
    [[94, 14, 86, 24], [94, 42, 86, 32], [24, 15, 34, 23], [24, 41, 34, 33]].forEach(([x1, y1, x2, y2]) =>
        make('line', { x1, y1, x2, y2, class: 'tire-arm' }));
    make('rect', { x: 4, y: 11, width: 7, height: 34, rx: 2, class: 'car-wing' });
    make('path', { d: 'M 11 22 L 40 17 L 92 23 L 111 25.6 Q 116 28 111 30.4 L 92 33 L 40 39 L 11 34 Z', class: 'car-body' });
    make('ellipse', { cx: 52, cy: 28, rx: 21, ry: 11.5, class: 'car-body' });
    make('rect', { x: 104, y: 7, width: 7, height: 42, rx: 2, class: 'car-wing' });
    make('ellipse', { cx: 71, cy: 28, rx: 6.5, ry: 3.8, class: 'car-cockpit' });
    const tires = TIRE_SPOTS.map(([x, y, width, height], i) => {
        const group = make('g', { class: 'tire' });
        const title = make('title', {}, group);
        const shell = make('rect', { x, y, width, height, rx: 3.2, class: 'tire-shell' }, group);
        const fill = make('rect', { x: x + 1.6, y: y + 1.6, width: width - 3.2, height: height - 3.2, rx: 2, class: 'tire-fill' }, group);
        return { group, title, shell, fill, width: width - 3.2, name: TIRE_NAMES[i] };
    });
    return {
        set(i, life, temp, color) {
            const tire = tires[i];
            tire.group.setAttribute('class', `tire ${color}`);
            tire.fill.setAttribute('width', Math.max(0, tire.width * life / 100).toFixed(1));
            tire.title.textContent = `${tire.name} · ${Math.round(life)}% · ${tireTempText(temp)}`;
        }
    };
}

// The same colors for each sector: purple for the race's best in that sector, green for
// the car's own best, yellow otherwise
function sectorColor(car, i, raceBest) {
    const time = car.sectors && car.sectors[i];
    if (time == null) {
        return '';
    }
    const best = raceBest && raceBest[i];
    if (best && best.number === car.number && Math.abs(best.time - time) < 1e-6) {
        return 'is-purple';
    }
    return car.best_sectors && Math.abs(car.best_sectors[i] - time) < 1e-6 ? 'is-green' : 'is-yellow';
}

// Last lap against the car's own best: "PB" when it just set it
function deltaToBest(car) {
    if (!car.last_lap || !car.best_lap) {
        return { text: '--', color: '' };
    }
    const delta = car.last_lap - car.best_lap;
    return delta < 1e-6 ? { text: 'PB', color: 'is-green' } : { text: `+${delta.toFixed(3)}`, color: 'is-yellow' };
}

function healthClass(value, warn, bad) {
    return value <= bad ? 'is-bad' : value <= warn ? 'is-warn' : 'is-good';
}

// Column renderers shared by the dashboard and the results page
const COLUMNS = {
    position: {
        render(cell, car, place, context) {
            const delta = context.deltas ? context.deltas.get(car.number) || 0 : 0;
            const parts = [el('span', 'pos-num', place)];
            if (delta) {
                const change = el('span', delta > 0 ? 'pos-delta is-up' : 'pos-delta is-down');
                change.append(icon(delta > 0 ? 'arrowtriangle.up.fill' : 'arrowtriangle.down.fill'), String(Math.abs(delta)));
                parts.push(change);
            }
            cell.replaceChildren(...parts);
            cell.dataset.place = place <= 3 ? place : '';
        }
    },
    car: {
        render(cell, car) {
            const badge = el('span', 'car-badge', car.number);
            badge.style.setProperty('--team', teamColor(car));
            cell.replaceChildren(badge);
        }
    },
    driver: {
        render(cell, car, place, context) {
            const bar = el('span', 'team-bar');
            bar.style.setProperty('--team', teamColor(car));
            const badgeKinds = context.badges ? context.badges.get(car.number) || [] : [];
            const key = `${car.number}|${car.name}|${car.flag || ''}|${badgeKinds.join(',')}`;
            if (cell.dataset.shows === key) {
                return;                      // same car, same badges: a scrolling name keeps going
            }
            cell.dataset.shows = key;
            const name = scrollingName('driver-name', car.name);
            const parts = [bar, name];
            if (car.flag) {
                parts.splice(1, 0, flagImage(car.flag));
            }
            badgeKinds.forEach(kind => {
                parts.push(el('span', `row-badge badge-${kind}`, { pit: 'Pit', crash: 'Crash', penalty: 'Penalty' }[kind]));
            });
            cell.className = 'driver-cell';
            linkDriver(cell, car);
            // a real driver's name shows who they drive for and their season when pointed at
            cell.title = [car.name, car.age && `age ${car.age}`, car.about].filter(Boolean).join(' · ');
            const line = el('span', 'driver-line');
            line.append(...parts);
            cell.replaceChildren(line);
            fitMarquee(name);
        }
    },
    gap: {
        numeric: true,
        render(cell, car, place, context) {
            if (car.out) {
                cell.textContent = 'Out';
                cell.className = 'num timing is-out';
                cell.title = `Out of the race on lap ${car.out_lap}: ${outWhy(car)}`;
                return;
            }
            cell.title = '';
            if (place === 1) {
                cell.textContent = context && context.finished ? 'Winner' : 'Leader';
                cell.className = 'num timing is-green';
                return;
            }
            cell.textContent = `+${gapText(context.gapOf(car))}`;
            // Within a second of the car ahead: a battle
            const battle = context.intervalOf && context.intervalOf(car) < 1;
            cell.className = `num timing${battle ? ' is-battle' : ''}`;
        }
    },
    sectors: {
        render(cell, car, place, context) {
            const bars = el('span', 'sector-bars');
            bars.append(...[0, 1, 2].map(i => el('span', `sector ${sectorColor(car, i, context.bestSectors)}`)));
            cell.replaceChildren(bars);
            cell.title = car.sectors ? car.sectors.map((time, i) => `S${i + 1} ${time.toFixed(3)}`).join(' · ') : '';
        }
    },
    lastLap: {
        numeric: true,
        render(cell, car, place, context) {
            cell.textContent = car.out ? `L${car.out_lap}` : car.last_lap ? lapText(car.last_lap) : '--.---';
            cell.className = `num timing lap-time ${lapColor(car, context.fastest)}`;
        }
    },
    total: {
        numeric: true,
        render(cell, car) {
            cell.textContent = car.out ? `Out · L${car.out_lap}` : raceText(car.total_race_time);
            cell.className = 'num timing';
        }
    },
    // the finished table's: the gap to the car ahead (cyan inside a second), the best lap (purple
    // for the race's fastest), the stops
    interval: {
        numeric: true,
        render(cell, car, place, context) {
            const gap = place === 1 || car.out ? null : context.intervalOf(car);
            cell.textContent = gap === null ? '' : `+${gapText(gap)}`;
            cell.className = `num timing${gap !== null && gap < 1 ? ' is-battle' : ''}`;
        }
    },
    best: {
        numeric: true,
        render(cell, car, place, context) {
            const fastest = context.fastest && context.fastest.number === car.number;
            cell.textContent = car.best_lap ? lapText(car.best_lap) : '--';
            cell.className = `num timing lap-time${fastest ? ' is-purple' : ''}`;
            cell.title = fastest ? 'The fastest lap of the race' : '';
        }
    },
    stops: {
        numeric: true,
        render(cell, car) {
            cell.textContent = car.stops ?? '--';
            cell.className = 'num timing';
        }
    },
    // the stats table's: where the car started, the laps it led, and the mode's own column
    grid: {
        numeric: true,
        render(cell, car) {
            cell.textContent = car.grid || '--';
            cell.className = 'num timing';
        }
    },
    led: {
        numeric: true,
        render(cell, car) {
            cell.textContent = car.laps_led || '·';
            cell.className = `num timing${car.laps_led ? ' is-led' : ''}`;
        }
    },
    stagePoints: {
        numeric: true, head: 'Stage', title: 'Stage points',
        render(cell, car) {
            cell.textContent = car.stage_points || '·';
            cell.className = 'num timing';
        }
    },
    compoundsRun: {
        numeric: true, head: 'Tires', title: 'The compounds each car ran',
        render(cell, car) {
            cell.replaceChildren(...(car.compounds_used || []).map(name => {
                const letter = el('span', 'compound-letter', name);
                letter.dataset.compound = name;
                return letter;
            }));
            cell.className = `num timing${car.compound_penalty ? ' is-down' : ''}`;
            cell.title = car.compound_penalty ? 'One compound only: penalised at the flag' : '';
        }
    },
    tire: {
        numeric: true,
        render(cell, car) {
            cell.textContent = `${car.tire_life.toFixed(0)}%`;
            const tires = car.tread === 'wet' ? 'W' : car.compound;     // wet-weather tires show as W
            if (tires) {
                const dot = document.createElement('span');
                dot.className = 'compound-letter';
                dot.dataset.compound = tires;
                dot.textContent = tires;
                cell.prepend(dot);
            }
            cell.append(gauge(car.tire_life, healthClass(car.tire_life, 50, 25)));
            cell.className = `num timing ${healthClass(car.tire_life, 50, 25)}`;
        }
    },
    fuel: {
        numeric: true,
        render(cell, car) {
            cell.textContent = `${car.fuel_level.toFixed(0)}%`;
            cell.append(gauge(car.fuel_level, healthClass(car.fuel_level, 40, 15)));
            cell.className = `num timing ${healthClass(car.fuel_level, 40, 15)}`;
        }
    }
};

// A small gauge after a share, like a battery's: it drains as the stint goes, green, then
// yellow, then red
function gauge(share, health) {
    const bar = el('span', `gauge ${health}`);
    const fill = el('i');
    fill.style.width = `${Math.max(0, Math.min(100, share))}%`;
    bar.append(fill);
    return bar;
}

// Why a NASCAR car is out of the race, in words
const outWhy = car => (car.out === 'crash' ? 'accident damage' : 'mechanical');

// Gap helpers built from total race time, right even before the first lap
function timingContext(cars) {
    const leaderTime = cars.length ? cars[0].total_race_time : 0;
    const ahead = new Map(cars.map((car, index) => [car.number, index > 0 ? cars[index - 1] : null]));
    return {
        gapOf: car => car.total_race_time - leaderTime,
        intervalOf: car => {
            const previous = ahead.get(car.number);
            return previous ? car.total_race_time - previous.total_race_time : Infinity;
        }
    };
}

// ---------------------------------------------------------------------------
// Globe on the setup page, the Earth floating as a volume: a satellite image of the planet (NASA's Blue Marble) drawn with WebGL,
// lit from the top left, the sun glinting off the oceans, a thin blue atmosphere.
// Track pins and labels go on a canvas over it. It spins on Random and turns to
// face a chosen track. Drag or scroll to spin it, pinch to zoom, click a pin to
// pick that track. Without WebGL it falls back to drawn continents.
//
// Orthographic projection: a point at latitude p, longitude l, with the view
// centred on (p0, l0), lands at
//   x = R cos p sin(l - l0),   y = R (cos p0 sin p - sin p0 cos p cos(l - l0))
// and faces us when sin p0 sin p + cos p0 cos p cos(l - l0) > 0. The WebGL
// shader runs this backwards for every pixel to find which part of the map it shows.
// ---------------------------------------------------------------------------

const EARTH_SHADER = `
precision highp float;
uniform sampler2D earth;
uniform vec2 center;        // the planet's centre, in canvas pixels from the bottom left
uniform float radius;       // in canvas pixels
uniform vec2 tilt;          // sine and cosine of the latitude the view is centred on
uniform float spin;         // the longitude in the middle, as a share of a turn
void main() {
    vec2 p = (gl_FragCoord.xy - center) / radius;
    float d = length(p);
    float cover = 1.0 - smoothstep(1.0 - 1.5 / radius, 1.0, d);
    float halo = (1.0 - smoothstep(0.0, 0.1, d - 1.0)) * smoothstep(0.96, 1.0, d);
    vec4 atmosphere = vec4(0.45, 0.72, 1.0, 1.0) * halo * halo * 0.55;
    if (cover <= 0.0) {
        gl_FragColor = atmosphere;
        return;
    }
    // The point on the sphere under this pixel, turned back to the map
    vec3 n = d < 1.0 ? vec3(p, sqrt(1.0 - d * d)) : vec3(p / d, 0.0);
    float y = tilt.y * n.y + tilt.x * n.z;
    float z = tilt.y * n.z - tilt.x * n.y;
    float lat = asin(clamp(y, -1.0, 1.0));
    float u = atan(n.x, z) / 6.2831853 + spin;
#ifdef SEAMLESS
    // Two ways of wrapping the longitude, with their seams in different places: use the
    // one without a seam here, or the texture blurs into a line where it wraps round
    float u1 = fract(u);
    float u2 = fract(u + 0.5) - 0.5;
    u = fwidth(u1) <= fwidth(u2) + 0.0001 ? u1 : u2;
#endif
    vec3 color = texture2D(earth, vec2(u, 0.5 - lat / 3.1415927)).rgb;

    // Oceans: lift the deep navy to a clear blue, keeping the shallows
    float ocean = smoothstep(0.04, 0.16, color.b - max(color.r, color.g));
    float deep = 1.0 - smoothstep(0.12, 0.42, color.g);
    color = mix(color, color * 1.08 + vec3(0.03, 0.16, 0.38) * deep, ocean * 0.9);
    color = mix(vec3(dot(color, vec3(0.3, 0.59, 0.11))), color, 1.12);

    // Light from the top left, soft so the far side never goes black,
    // and the sun glinting off the water
    vec3 light = normalize(vec3(-0.45, 0.5, 0.75));
    color *= 0.42 + 0.72 * max(dot(n, light), 0.0);
    vec3 glint = normalize(light + vec3(0.0, 0.0, 1.0));
    color += vec3(1.0, 0.96, 0.88) * pow(max(dot(n, glint), 0.0), 70.0) * 0.55 * ocean;

    // Haze thickening toward the edge
    color = mix(color, vec3(0.55, 0.78, 1.0), pow(1.0 - n.z, 3.0) * 0.65);
    gl_FragColor = vec4(color, 1.0) * cover + atmosphere * (1.0 - cover);
}`;

// The planet itself, drawn with WebGL. Returns null when WebGL isn't available.
function createEarth(canvas) {
    const gl = canvas.getContext('webgl', { alpha: true, premultipliedAlpha: true, antialias: false });
    if (!gl) {
        return null;
    }
    const compile = (type, source) => {
        const shader = gl.createShader(type);
        gl.shaderSource(shader, source);
        gl.compileShader(shader);
        if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
            console.error('Globe shader:', gl.getShaderInfoLog(shader));
        }
        return shader;
    };
    const program = gl.createProgram();
    gl.attachShader(program, compile(gl.VERTEX_SHADER, 'attribute vec2 corner; void main() { gl_Position = vec4(corner, 0.0, 1.0); }'));
    const seamless = gl.getExtension('OES_standard_derivatives')
        ? '#extension GL_OES_standard_derivatives : enable\n#define SEAMLESS\n' : '';
    gl.attachShader(program, compile(gl.FRAGMENT_SHADER, seamless + EARTH_SHADER));
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
        return null;
    }
    gl.useProgram(program);

    // One rectangle over the whole canvas; the shader does the rest
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    const corner = gl.getAttribLocation(program, 'corner');
    gl.enableVertexAttribArray(corner);
    gl.vertexAttribPointer(corner, 2, gl.FLOAT, false, 0, 0);
    const uniform = name => gl.getUniformLocation(program, name);
    const where = { center: uniform('center'), radius: uniform('radius'), tilt: uniform('tilt'), spin: uniform('spin') };

    const earth = { ready: false, draw };
    const image = new Image();
    image.onload = () => {
        gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, image);
        gl.generateMipmap(gl.TEXTURE_2D);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        earth.ready = true;
    };
    image.src = '/static/images/earth.jpg';

    // view: { lat, lon } in degrees; radius in CSS pixels
    function draw(view, radius, ratio) {
        const width = canvas.width;
        const height = canvas.height;
        gl.viewport(0, 0, width, height);
        gl.clearColor(0, 0, 0, 0);
        gl.clear(gl.COLOR_BUFFER_BIT);
        const lat = view.lat * Math.PI / 180;
        gl.uniform2f(where.center, width / 2, height / 2);
        gl.uniform1f(where.radius, radius * ratio);
        gl.uniform2f(where.tilt, Math.sin(lat), Math.cos(lat));
        gl.uniform1f(where.spin, (((view.lon / 360 + 0.5) % 1) + 1) % 1);
        gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    }
    return earth;
}

// The nearest town or city of 30,000 people or more, from a list kept with the app (public
// domain, from Natural Earth), so a location is named without sending it anywhere.
// Each entry is [latitude, longitude, name, state or country]. Loaded only when needed.
let placesList = null;
async function nearestPlace(spot) {
    try {
        placesList = placesList || await getJSON('/static/data/places.json');
    } catch (error) {
        return null;
    }
    let best = null;
    let bestKm = Infinity;
    placesList.forEach(([lat, lon, name, region]) => {
        const km = distanceKm(spot, { lat, lon });
        if (km < bestKm) {
            bestKm = km;
            best = region ? `${name}, ${region}` : name;
        }
    });
    return best;
}

// Distance between two places on Earth along its surface, in kilometers
function distanceKm(a, b) {
    const rad = Math.PI / 180;
    const dLat = (b.lat - a.lat) * rad;
    const dLon = (b.lon - a.lon) * rad;
    const h = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin(dLon / 2) ** 2;
    return 6371 * 2 * Math.asin(Math.sqrt(h));
}

function createGlobe(canvas, earthCanvas, hit, initialMarkers, initialPick) {
    let markers = initialMarkers;            // the pins: tracks, or (in the Drivers tab) where the drivers are from
    let onPick = initialPick;
    const ctx = canvas.getContext('2d');
    const earth = createEarth(earthCanvas);
    const rad = Math.PI / 180;
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const PLANET = 0.475 / 1.6;              // the planet's radius as a share of the canvas, which has room to zoom in
    const ZOOM_IN = 1.5;                     // pinching can grow it this far, behind the windows, and back
    const font = getComputedStyle(document.body).fontFamily;
    let land = [];                           // drawn continents, for when WebGL isn't there
    let size = 0;
    let ratio = 1;
    let view = { lat: 18, lon: -40 };        // where the globe is pointing now (degrees)
    let zoom = 1;
    let target = null;                       // where it's turning to, or null
    let spinning = true;                     // Random: turning on its own
    let velocity = 0;                        // degrees a second, after a flick
    let restUntil = 0;                       // after you touch it, it stays put a while
    let selected = null;
    let hovered = null;
    let pins = [];                           // where each pin was drawn, for clicks
    let you = null;                          // where you are, once you've shared it
    let pinned = null;                       // a place the page shows in the blue dot's stead for a while (Settings: the studio),
                                             // on its own: no track pins and no label
    const dot = () => pinned || you;
    let showYou = false;                     // label the blue dot until a track is picked

    function faceYou() {
        const spot = dot();
        if (!spot) {
            return;
        }
        spinning = false;
        velocity = 0;
        showYou = true;
        target = { lat: Math.max(-60, Math.min(60, spot.lat + 8)), lon: spot.lon };
    }
    let drag = null;
    let last = performance.now();

    const wrap = lon => ((lon + 540) % 360) - 180;
    const radius = () => size * PLANET * zoom;

    if (!earth) {
        fetch('/static/data/globe-land.json')
            .then(response => response.json())
            .then(rings => {
                land = rings.map(flat => {
                    const ring = new Float32Array(flat.length / 2 * 3);
                    for (let i = 0, j = 0; i < flat.length; i += 2, j += 3) {
                        const lat = flat[i + 1] * rad;
                        ring[j] = Math.sin(lat);
                        ring[j + 1] = Math.cos(lat);
                        ring[j + 2] = flat[i] * rad;
                    }
                    return ring;
                });
            })
            .catch(error => console.error('Globe map did not load:', error));
    }

    function resize() {
        ratio = Math.min(window.devicePixelRatio || 1, 2);
        size = canvas.clientWidth;
        [canvas, earthCanvas].forEach(layer => {
            layer.width = Math.round(size * ratio);
            layer.height = Math.round(size * ratio);
        });
        ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
        sizeHit();
    }

    // The area you can grab is the planet itself
    function sizeHit() {
        const diameter = radius() * 2;
        hit.style.width = hit.style.height = `${diameter}px`;
    }

    // Drawn continents, for when WebGL isn't there
    function drawFlat(c, r, sinLat0, cosLat0, lon0) {
        ctx.save();
        ctx.beginPath();
        ctx.arc(c, c, r, 0, Math.PI * 2);
        ctx.clip();
        const ocean = ctx.createRadialGradient(c - r * 0.45, c - r * 0.5, r * 0.05, c, c, r * 1.05);
        ocean.addColorStop(0, '#4aa3f0');
        ocean.addColorStop(1, '#0b3f86');
        ctx.fillStyle = ocean;
        ctx.fillRect(c - r, c - r, r * 2, r * 2);
        ctx.fillStyle = '#a9c98a';
        ctx.beginPath();
        land.forEach(ring => {
            let visible = false;
            for (let j = 0; j < ring.length && !visible; j += 3) {
                visible = sinLat0 * ring[j] + cosLat0 * ring[j + 1] * Math.cos(ring[j + 2] - lon0) > 0;
            }
            if (!visible) {
                return;     // round the back: pushed onto the edge it would fill the disc
            }
            for (let j = 0; j < ring.length; j += 3) {
                const dLon = ring[j + 2] - lon0;
                const cosD = Math.cos(dLon);
                let x = ring[j + 1] * Math.sin(dLon);
                let y = cosLat0 * ring[j] - sinLat0 * ring[j + 1] * cosD;
                if (sinLat0 * ring[j] + cosLat0 * ring[j + 1] * cosD <= 0) {
                    const length = Math.hypot(x, y) || 1;
                    x /= length;
                    y /= length;
                }
                if (j === 0) ctx.moveTo(c + r * x, c - r * y); else ctx.lineTo(c + r * x, c - r * y);
            }
            ctx.closePath();
        });
        ctx.fill();
        ctx.restore();
    }

    // A glass label above a point: the name, and under it in small grey text a second line
    // when there is one (a driver's hometown)
    function label(x, y, text, sub) {
        ctx.font = `400 11px ${font}`;
        const subWidth = sub ? ctx.measureText(sub).width : 0;
        ctx.font = `600 12px ${font}`;
        const width = Math.max(ctx.measureText(text).width, subWidth) + 20;
        const height = sub ? 36 : 24;
        const lx = Math.min(size - width - 4, Math.max(4, x - width / 2));
        const ly = y - 10 - height;
        ctx.shadowColor = 'rgba(0, 0, 0, 0.35)';
        ctx.shadowBlur = 10;
        ctx.fillStyle = 'rgba(28, 30, 40, 0.8)';
        ctx.beginPath();
        ctx.roundRect(lx, ly, width, height, 12);
        ctx.fill();
        ctx.shadowColor = 'transparent';
        ctx.strokeStyle = 'rgba(255, 255, 255, 0.28)';
        ctx.lineWidth = 1;
        ctx.stroke();
        ctx.fillStyle = '#fff';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(text, lx + width / 2, ly + 12.5);
        if (sub) {
            ctx.font = `400 11px ${font}`;
            ctx.fillStyle = 'rgba(235, 235, 245, 0.6)';
            ctx.fillText(sub, lx + width / 2, ly + 25.5);
        }
    }

    // The chosen track: an Apple Maps marker, a red balloon with a chequered flag in it,
    // standing on the spot, which pulses
    function marker(x, y, now) {
        for (const offset of [0, 0.5]) {
            const pulse = (now / 1700 + offset) % 1;
            ctx.strokeStyle = `rgba(255, 69, 58, ${0.8 * (1 - pulse)})`;
            ctx.lineWidth = 2;
            ctx.beginPath();
            ctx.ellipse(x, y, 5 + pulse * 20, (5 + pulse * 20) * 0.55, 0, 0, Math.PI * 2);
            ctx.stroke();
        }
        const headY = y - 24;
        ctx.shadowColor = 'rgba(0, 0, 0, 0.4)';
        ctx.shadowBlur = 8;
        ctx.shadowOffsetY = 2;
        ctx.fillStyle = '#ff453a';
        ctx.beginPath();
        ctx.arc(x, headY, 13, Math.PI * 0.72, Math.PI * 2.28);
        ctx.lineTo(x, y - 3);
        ctx.closePath();
        ctx.fill();
        ctx.shadowColor = 'transparent';
        ctx.shadowOffsetY = 0;
        ctx.strokeStyle = '#fff';
        ctx.lineWidth = 2;
        ctx.stroke();
        // Chequered flag
        const cell = 3.4;
        ctx.fillStyle = '#fff';
        for (let row = 0; row < 3; row++) {
            for (let column = 0; column < 3; column++) {
                if ((row + column) % 2 === 0) {
                    ctx.fillRect(x - cell * 1.5 + column * cell, headY - cell * 1.5 + row * cell, cell, cell);
                }
            }
        }
        ctx.beginPath();
        ctx.arc(x, y, 2.5, 0, Math.PI * 2);
        ctx.fill();
        return headY - 6;
    }

    function draw(now) {
        const c = size / 2;
        const r = radius();
        const lat0 = view.lat * rad;
        const lon0 = view.lon * rad;
        const sinLat0 = Math.sin(lat0);
        const cosLat0 = Math.cos(lat0);
        ctx.clearRect(0, 0, size, size);

        if (earth && earth.ready) {
            earth.draw(view, r, ratio);
        } else if (!earth) {
            drawFlat(c, r, sinLat0, cosLat0, lon0);
        }

        // Pins: small white lights, the hovered one bigger; the chosen one is a marker (none
        // while a place is pinned)
        pins = [];
        let chosen = null;
        (pinned ? [] : markers).forEach(spot => {
            const lat = spot.lat * rad;
            const dLon = spot.lon * rad - lon0;
            const facing = sinLat0 * Math.sin(lat) + cosLat0 * Math.cos(lat) * Math.cos(dLon);
            if (facing <= 0.08) {
                return;
            }
            const x = c + r * Math.cos(lat) * Math.sin(dLon);
            const y = c - r * (cosLat0 * Math.sin(lat) - sinLat0 * Math.cos(lat) * Math.cos(dLon));
            pins.push({ id: spot.id, x, y });
            if (spot.id === selected) {
                chosen = { x, y, spot };
                return;
            }
            const big = spot.id === hovered;
            ctx.globalAlpha = Math.min(1, facing * 3);
            ctx.shadowColor = 'rgba(0, 0, 0, 0.5)';
            ctx.shadowBlur = 5;
            ctx.fillStyle = '#fff';
            ctx.beginPath();
            ctx.arc(x, y, big ? 6.5 : 4, 0, Math.PI * 2);
            ctx.fill();
            ctx.shadowColor = 'transparent';
            ctx.fillStyle = '#ff453a';
            ctx.beginPath();
            ctx.arc(x, y, big ? 3.5 : 1.8, 0, Math.PI * 2);
            ctx.fill();
            ctx.globalAlpha = 1;
            if (big) {
                label(x, y + 8, spot.short, spot.sub);
            }
        });
        if (chosen) {
            const top = marker(chosen.x, chosen.y, now);
            label(chosen.x, top + 2, chosen.spot.short, chosen.spot.sub);
        }

        // Where you are, if you've shared it (or the place pinned in its stead): a blue dot in a
        // white ring, pulsing, like Apple Maps
        if (dot()) {
            const lat = dot().lat * rad;
            const dLon = dot().lon * rad - lon0;
            const facing = sinLat0 * Math.sin(lat) + cosLat0 * Math.cos(lat) * Math.cos(dLon);
            if (facing > 0.05) {
                const x = c + r * Math.cos(lat) * Math.sin(dLon);
                const y = c - r * (cosLat0 * Math.sin(lat) - sinLat0 * Math.cos(lat) * Math.cos(dLon));
                pins.push({ id: 'you', x, y });
                const pulse = (now / 2000) % 1;
                ctx.fillStyle = `rgba(10, 132, 255, ${0.35 * (1 - pulse)})`;
                ctx.beginPath();
                ctx.arc(x, y, 8 + pulse * 22, 0, Math.PI * 2);
                ctx.fill();
                ctx.shadowColor = 'rgba(0, 0, 0, 0.45)';
                ctx.shadowBlur = 6;
                ctx.fillStyle = '#fff';
                ctx.beginPath();
                ctx.arc(x, y, 8, 0, Math.PI * 2);
                ctx.fill();
                ctx.shadowColor = 'transparent';
                ctx.fillStyle = '#0a84ff';
                ctx.beginPath();
                ctx.arc(x, y, 5.6, 0, Math.PI * 2);
                ctx.fill();
                if (!pinned && (hovered === 'you' || showYou)) {
                    label(x, y + 8, youLabel());
                }
            }
        }
    }

    // Where you are by name ("Omaha, Nebraska"), and how far it is to the chosen track
    function youLabel() {
        const spot = markers.find(m => m.id === selected);
        const place = you.place || 'Your location';
        if (!spot) {
            return place;
        }
        // In the chosen mode's unit, as the track lengths beside it: miles for NASCAR (and an
        // oval), kilometres for Formula 1 (and a road circuit)
        const metric = unitsFor(localStorage.getItem('mode'), spot) === 'metric';
        const km = distanceKm(you, spot);
        const amount = metric ? km : km * 0.621371;
        return `${place} · ${Math.round(amount).toLocaleString()} ${metric ? 'km' : 'mi'} to ${spot.short}`;
    }

    function pinAt(event) {
        const box = canvas.getBoundingClientRect();
        const x = event.clientX - box.left;
        const y = event.clientY - box.top;
        let best = null;
        let bestDistance = 16;
        pins.forEach(pin => {
            // The chosen one's marker stands above its spot, so it can be clicked there too
            const distance = Math.min(Math.hypot(pin.x - x, pin.y - y),
                pin.id === selected ? Math.hypot(pin.x - x, pin.y - 24 - y) : Infinity);
            if (distance < bestDistance) {
                best = pin.id;
                bestDistance = distance;
            }
        });
        return best;
    }

    // Drag to spin, with a flick carrying on; a click without moving picks a pin
    hit.addEventListener('pointerdown', event => {
        // a drag spins the globe, never selects the page around it (Safari would start a
        // selection as the pointer left the planet)
        event.preventDefault();
        window.getSelection()?.removeAllRanges();
        document.body.classList.add('is-spinning-globe');
        hit.setPointerCapture(event.pointerId);
        drag = { x: event.clientX, y: event.clientY, moved: 0, time: performance.now() };
        target = null;
        velocity = 0;
        hit.classList.add('is-dragging');
    });
    hit.addEventListener('pointermove', event => {
        if (!drag) {
            hovered = pinAt(event);
            hit.style.cursor = hovered ? 'pointer' : '';
            return;
        }
        const dx = event.clientX - drag.x;
        const dy = event.clientY - drag.y;
        const now = performance.now();
        const degrees = 1 / (radius() * rad);
        view.lon = wrap(view.lon - dx * degrees);
        view.lat = Math.max(-70, Math.min(70, view.lat + dy * degrees));
        const seconds = Math.max(0.008, (now - drag.time) / 1000);
        velocity = velocity * 0.5 + (-dx * degrees / seconds) * 0.5;
        Object.assign(drag, { x: event.clientX, y: event.clientY, time: now, moved: drag.moved + Math.hypot(dx, dy) });
        restUntil = now + 4000;
    });
    const release = event => {
        document.body.classList.remove('is-spinning-globe');
        if (!drag) {
            return;
        }
        if (drag.moved < 5) {
            velocity = 0;
            const id = pinAt(event);
            if (id === 'you') {
                faceYou();
            } else if (id) {
                showYou = false;
                onPick(id);
            }
        } else if (performance.now() - drag.time > 120) {
            velocity = 0;   // held still before letting go: no flick
        }
        drag = null;
        restUntil = performance.now() + 4000;
        hit.classList.remove('is-dragging');
    };
    hit.addEventListener('pointerup', release);
    hit.addEventListener('pointercancel', release);
    hit.addEventListener('pointerleave', () => {
        if (!drag) {
            hovered = null;
        }
    });

    // Scroll spins it round; pinch (or ctrl + scroll) zooms
    hit.addEventListener('wheel', event => {
        event.preventDefault();
        if (event.ctrlKey) {
            zoom = Math.max(1, Math.min(ZOOM_IN, zoom * Math.exp(-event.deltaY * 0.01)));
            sizeHit();
        } else {
            target = null;
            velocity = 0;
            view.lon = wrap(view.lon + (event.deltaX + event.deltaY) * 0.35 / (radius() * rad));
        }
        restUntil = performance.now() + 4000;
    }, { passive: false });

    // Safari sends a trackpad pinch as gesture events rather than ctrl + scroll
    let pinchStart = 1;
    hit.addEventListener('gesturestart', event => {
        event.preventDefault();
        pinchStart = zoom;
    });
    hit.addEventListener('gesturechange', event => {
        event.preventDefault();
        zoom = Math.max(1, Math.min(ZOOM_IN, pinchStart * event.scale));
        sizeHit();
        restUntil = performance.now() + 4000;
    });
    hit.addEventListener('gestureend', event => event.preventDefault());

    function frame(now) {
        const seconds = Math.min(0.05, (now - last) / 1000);
        last = now;
        if (!drag) {
            if (target) {
                // Glide to face the chosen track, the short way round
                const ease = reduceMotion ? 1 : 1 - Math.pow(0.03, seconds);
                view.lon += (((target.lon - view.lon + 540) % 360) - 180) * ease;
                view.lat += (target.lat - view.lat) * ease;
            } else if (Math.abs(velocity) > 1) {
                view.lon = wrap(view.lon + velocity * seconds);
                velocity *= Math.pow(0.08, seconds);
            } else if (spinning && now > restUntil && !reduceMotion) {
                view.lon = wrap(view.lon + 12 * seconds);
                view.lat += (18 - view.lat) * (1 - Math.pow(0.2, seconds));
            }
        }
        draw(now);
        requestAnimationFrame(frame);
    }

    resize();
    window.addEventListener('resize', resize);
    requestAnimationFrame(frame);

    return {
        spin() {
            spinning = true;
            target = null;
            selected = null;
        },
        // other pins, and what a click on one does
        setMarkers(list, pick) {
            markers = list;
            onPick = pick;
            selected = null;
            hovered = null;
        },
        focus(id) {
            const spot = markers.find(m => m.id === id);
            if (spot) {
                spinning = false;
                selected = id;
                velocity = 0;
                showYou = false;
                // face the track, tilted a touch so it sits just below the middle
                target = { lat: Math.max(-60, Math.min(60, spot.lat + 8)), lon: spot.lon };
            }
        },
        // A place shown as the blue dot instead of where you are, and the globe turned to it
        // (null puts your own location back, if you've shared it)
        pin(place) {
            pinned = place;
            if (place) {
                faceYou();
            } else {
                showYou = false;
                spinning = true;
                target = null;
            }
        },
        // Where you are, from the browser; the globe turns to it once it's known
        locate(quietly = false) {
            if (!navigator.geolocation) {
                return Promise.reject(new Error('Location is not available'));
            }
            return new Promise((resolve, reject) => {
                navigator.geolocation.getCurrentPosition(position => {
                    you = { lat: position.coords.latitude, lon: position.coords.longitude, place: null };
                    nearestPlace(you).then(place => { if (you) you.place = place; });
                    if (!quietly) {
                        faceYou();
                    }
                    resolve(you);
                }, reject, { maximumAge: 10 * 60 * 1000, timeout: 15000 });
            });
        }
    };
}

// ---------------------------------------------------------------------------
// Setup page (setup.html)
// ---------------------------------------------------------------------------

// ---- Leaderboard: every AI driver over every race finished on this machine ----
// On the finished board (with the race just run: its drivers lit, the players' scores set in
// among them) and on the home screen (no race: just the standings).
// Each all-time award's badge: an SF Symbol in its own color, like an award in Fitness
const AWARD_BADGES = {
    'All-time MVP': ['crown.fill', '#ffd60a'], 'Winningest': ['trophy.fill', '#ffd60a'],
    'Podium Machine': ['medal.fill', '#40c8e0'], 'Mr. Consistent': ['metronome.fill', '#63e6e2'],
    'Iron Man': ['figure.run', '#ff375f'], 'In Form': ['flame.fill', '#ff9f0a'], 'Ice Cold': ['snowflake', '#64d2ff'],
    'Lap Leader': ['flag.checkered', '#f2f2f7'], 'Fastest Hands': ['stopwatch.fill', '#bf5af2'],
    'Hard Charger': ['bolt.fill', '#30d158'], 'Climber': ['chart.line.uptrend.xyaxis', '#30d158'],
    'Still Waiting': ['hourglass', '#8e8e93'], 'Series War': ['flag.2.crossed.fill', '#ff453a']
};
// a race's own awards, on the finished screen's Stats tab
const RACE_AWARDS = {
    'Driver of the Day': ['star.fill', '#ffd60a'], 'Hard Charger': ['bolt.fill', '#30d158'],
    'Lap Leader': ['flag.checkered', '#f2f2f7'], 'Fastest Lap': ['stopwatch.fill', '#bf5af2'],
    'The Closer': ['flame.fill', '#ff9f0a'], 'Easy on the Car': ['leaf.fill', '#63e6e2'],
    'Rookie of the Race': ['sparkles', '#64d2ff'], 'Wrong Way': ['arrow.uturn.backward', '#ff453a'],
    "Body Shop's Favorite": ['bandage.fill', '#ff375f'], 'Wooden Spoon': ['tortoise.fill', '#ac8e68']
};
const BOARD_TOP = 20;          // the list shows the top twenty until Show all
// The five awards the board shows, each on the driver who holds it, the biggest first: racing's
// own prizes, the ones Formula 1 and NASCAR hand out beside the podium, by their short names (the
// champion, the most wins, the fastest lap, the lap leader, and NASCAR's Hard Charger for the
// most places made up). The record works out other awards too; these are the five. Each: the
// record's award, the prize's name, and what it's for.
const BOARD_AWARDS = [
    ['All-time MVP', 'Champion', 'most points a race'],
    ['Winningest', 'Most Wins', 'most wins'],
    ['Fastest Hands', 'Fastest Lap', 'most fastest laps'],
    ['Lap Leader', 'Lap Leader', 'most laps led'],
    ['Hard Charger', 'Hard Charger', 'most places gained']
];

// A driver's photo in a circle, or their initials
function boardPhoto(className, name, photo) {
    const circle = el('span', className);
    if (photo) circle.style.backgroundImage = `url("${photo}")`;
    else {
        circle.classList.add('is-initials');
        circle.textContent = initialsOf(name);
    }
    return circle;
}

const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`;

// An award a driver holds, as a small capsule in the award's colour (the fastest lap's purple, as
// on a timing screen): its symbol, and its name too on the first one (the others say theirs to a
// pointer or a screen reader), so colour and shape are never all there is to go on
function awardCapsule(award, named) {
    const [symbol, color] = AWARD_BADGES[award.title] || ['star.fill', '#8e8e93'];
    const capsule = el('span', `award-capsule${named ? ' is-named' : ''}`);
    capsule.style.setProperty('--award', color);
    capsule.setAttribute('role', 'img');
    const name = award.label || award.title;
    const says = `${name}, for the ${award.what}: ${award.detail}`;
    capsule.setAttribute('aria-label', says);
    capsule.title = says;
    capsule.append(icon(symbol));
    if (named) capsule.append(name);
    return capsule;
}
// A driver's awards, each by name, with what won it in words, so nobody has to guess what an
// award is for. On the podium the words sit under each capsule; in a row the capsules lead the
// line and the words end it ("NASCAR Cup Series · 52 races · 3 wins · 6 fastest laps"). In a row
// the wins are on the line already, so Most Wins needs no words there.
const awardReason = (award, inRow) => (inRow && award.title === 'Winningest' ? '' : award.detail);
const awardCapsules = (held, withReasons = true) => {
    const row = el('span', 'award-capsules');
    held.forEach(award => {
        row.append(awardCapsule(award, true));
        if (withReasons) row.append(el('span', 'award-reason', awardReason(award, false)));
    });
    return row;
};

// A row on the board, like Game Center's: the place (and how it moved), the photo, the name over a
// grey line, and one score; the rest is on their card, a click away
function boardRow(place, name, photo, line, score, move) {
    const row = el('li', 'board-row');
    row.tabIndex = 0;
    row.addEventListener('keydown', event => {
        if (event.key === 'Enter' || event.key === ' ') {
            event.preventDefault();
            row.click();
        }
    });
    const rank = el('span', 'board-rank', place);
    if (typeof place === 'number' && place <= 3) rank.dataset.place = place;
    if (move) rank.append(move);
    const text = el('div', 'board-row-text');
    text.append(scrollingName('board-name', name), el('p', 'board-row-line', line));
    const figure = el('span', 'board-row-score', score);
    row.append(rank, boardPhoto('board-photo', typeof name === 'string' ? name : '', photo), text, figure);
    return row;
}

function renderBoard(board, data, ids = { note: 'board-note', podium: 'board-podium', body: 'board-body', more: 'board-more' }) {
    const drivers = board.drivers;
    const note = document.getElementById(ids.note);
    if (note) note.textContent = board.races ? `All time · ${plural(board.races, 'race')}` : 'No races yet';

    // The all-time awards, by who holds them: shown on that driver, on the podium or in their row
    const held = {};
    BOARD_AWARDS.forEach(([title, label, what]) => {
        const award = (board.awards || []).find(other => other.title === title);
        if (award) (held[award.who] = held[award.who] || []).push({ ...award, label, what });
    });

    // One ranking for everyone: the drivers and the two players, each by their rating (below the
    // regulars while under three rated races), so a player good enough is on the podium and
    // everyone after them moves down a place
    const entries = [
        ...drivers.map(driver => ({ ...driver, player: false })),
        ...(board.players || []).map(player => ({ ...player, player: true }))
    ].sort((a, b) => (a.provisional - b.provisional) || (b.rating - a.rating) || (b.per_race - a.per_race) || (a.average - b.average) || (b.wins - a.wins));
    // the rating as it reads on the board, and what's behind it for a pointer resting on it
    const ratingText = entry => entry.rating.toLocaleString('en-US');
    const ratingTitle = entry => `${entry.name}: rating ${ratingText(entry)}`
        + (entry.peak && entry.peak > entry.rating ? ` (best ${entry.peak.toLocaleString('en-US')})` : '')
        + ` · ${entry.per_race.toFixed(1)} points a race over ${plural(entry.races, 'race')}`;
    // a player's car in the race just run, their slot, picture and the line under their name
    const playerOf = entry => {
        const car = data ? data.cars.find(other => isPlayer(other) && other.name === entry.name) : null;
        return {
            car, slot: car ? car.ai_or_player : entry.slot,
            // with the pictures' version, as everywhere else (without it Safari can show one it kept from before)
            picture: entry.picture ? `/static/images/profiles/${entry.picture}?v=${PROFILE_VERSION}` : null,
            line: [car ? `This race P${data.cars.indexOf(car) + 1}` : 'You', plural(entry.races, 'race'), plural(entry.wins, 'win')].join(' · ')
        };
    };

    // the podium: the top three's photos, the first in the middle and biggest, like Game Center's;
    // not gold, silver and bronze (the race's podium has those) but the materials of a members' club:
    // black and gold, black titanium, platinum
    const podium = document.getElementById(ids.podium);
    podium.hidden = !board.races || !entries.length;
    podium.replaceChildren(...[1, 0, 2].filter(index => entries[index]).map(index => {
        const entry = entries[index];
        const you = entry.player ? playerOf(entry) : null;
        const spot = el('div', `lb-spot is-${index + 1}${you && you.slot ? ` is-you player-${you.slot}` : ''}`);
        spot.dataset.driver = entry.name;
        if (you && you.car) linkDriver(spot, you.car);
        spot.title = ratingTitle(entry);
        const photo = boardPhoto('lb-photo', entry.name, you ? you.picture : entry.photo);
        photo.append(el('span', 'lb-place', ['I', 'II', 'III'][index]));      // the all-time board's places in Roman numerals
        const score = el('p', 'lb-score', ratingText(entry));
        score.append(el('span', 'board-row-unit', 'rating'));
        spot.append(photo, scrollingName('lb-name', entry.name), score);
        if (!entry.player && held[entry.name]) spot.append(awardCapsules(held[entry.name]));
        return spot;
    }));

    // the rest, a row each from 4th: the top twenty, then Show all; the players lit in their colour
    // with their own picture (and, after a race, how they finished it), and always in view
    const rows = entries.slice(3).map((entry, offset) => {
        const place = offset + 4;
        if (entry.player) {
            const you = playerOf(entry);
            const row = boardRow(place, entry.name, you.picture, you.line, ratingText(entry));
            row.classList.add('is-you');
            if (you.slot) row.classList.add(`player-${you.slot}`);
            if (entry.provisional) row.classList.add('is-provisional');
            row.dataset.driver = entry.name;
            row.dataset.rank = place;
            if (you.car) linkDriver(row, you.car);
            row.title = ratingTitle(entry);
            return row;
        }
        let move = null;
        if (board.races > 1 && entry.moved !== undefined && entry.moved !== 0) {
            const moved = entry.moved;
            move = el('span', `board-move ${moved === null ? 'is-new' : moved > 0 ? 'is-up' : 'is-down'}`);
            if (moved) move.append(icon(moved > 0 ? 'arrowtriangle.up.fill' : 'arrowtriangle.down.fill'), String(Math.abs(moved)));
            else move.textContent = 'new';
        }
        // an award holder's line ends with what won the awards
        const reasons = (held[entry.name] || []).map(award => awardReason(award, true)).filter(Boolean);
        const row = boardRow(place, entry.name, entry.photo,
            [entry.series, plural(entry.races, 'race'), plural(entry.wins, 'win'), ...reasons].join(' · '), ratingText(entry), move);
        row.dataset.driver = entry.name;
        row.dataset.rank = place;
        if (held[entry.name]) {
            // an award holder: their awards lead the line under the name, and the row stays in view
            row.classList.add('has-award');
            row.querySelector('.board-row-line').prepend(awardCapsules(held[entry.name], false));
        }
        row.title = ratingTitle(entry);
        if (entry.provisional) {
            row.classList.add('is-provisional');
            row.title += ' · fewer than 3 rated races, so below everyone with 3 or more';
        }
        return row;
    });
    const body = document.getElementById(ids.body);
    body.replaceChildren(...rows);
    const more = document.getElementById(ids.more);
    const fold = () => {
        const all = body.classList.contains('shows-all');
        // the top twenty, and below them whoever is a player or holds an award
        rows.forEach(row => {
            row.hidden = !all && Number(row.dataset.rank) > BOARD_TOP && !row.classList.contains('is-you') && !row.classList.contains('has-award');
        });
        if (more) more.replaceChildren(all ? `Show top ${BOARD_TOP}` : `Show all ${entries.length}`, icon(all ? 'chevron.up' : 'chevron.down'));
        fitNames(body);
    };
    if (more) {
        more.hidden = entries.length <= BOARD_TOP;
        more.onclick = () => {
            body.classList.toggle('shows-all');
            fold();
        };
    }
    fold();

    fitNames(podium);
}

function initializeSetupPage() {
    // The sky behind the setup page is the one outside right now; with God mode on, the one it
    // stages (its weather, time of day and sky event), so the home screen can be shot that way too
    const STORMY = ['Rain', 'Downpour', 'Thunderstorm', 'Hail', 'Typhoon', 'Snow', 'Blizzard', 'Sandstorm', 'Heatwave', 'Fog'];
    function homeSky() {
        const now = new Date();
        const god = localStorage.getItem('god') === 'on';
        const time = god ? localStorage.getItem('godTime') : null;
        const hour = time !== null && time !== '' ? Number(time) / 60 : now.getHours() + now.getMinutes() / 60;
        const condition = (god && localStorage.getItem('godWeather')) || 'Partly Cloudy';
        const kind = god ? localStorage.getItem('godSky') : null;
        // an earthquake is a moment, not a sky; the worst of the weather needs stormy weather to be the worst of
        const sights = kind && kind !== 'earthquake' && (kind !== 'surge' || STORMY.includes(condition)) ? [{ kind, amount: 1 }] : [];
        backdrop.setScene(hour, condition, sights);
    }
    homeSky();

    // The cards start as the two saved players, every time, and whatever's changed on one is
    // saved to it, so their record carries on (by the player, through a change of name). The
    // shuffle deals someone new for one race instead: raced, they aren't recorded, and the next
    // visit starts with the saved two again.
    const saved = JSON.parse(document.getElementById('saved-players')?.textContent || '[]');
    // without them (an older server), two different pictures (clicking through to the same one is fine)
    const firstPicture = Math.floor(Math.random() * PROFILE_IMAGES.length);
    const secondPicture = (firstPicture + 1 + Math.floor(Math.random() * (PROFILE_IMAGES.length - 1))) % PROFILE_IMAGES.length;
    const savedPicture = (n, fallback) => (saved[n - 1] && PROFILE_IMAGES.includes(saved[n - 1].picture)
        ? PROFILE_IMAGES.indexOf(saved[n - 1].picture) : fallback);
    const players = [1, 2].map(n => ({
        picture: document.getElementById(`player${n}-picture`),
        name: document.getElementById(`player${n}-name`),
        shuffle: document.getElementById(`player${n}-shuffle`),
        numberText: document.getElementById(`player${n}-number`),
        ageText: document.getElementById(`player${n}-age`),
        flagText: document.getElementById(`player${n}-flag`),
        teamText: document.getElementById(`player${n}-team`),
        teamShown: document.getElementById(`player${n}-team-text`),
        nameShown: document.getElementById(`player${n}-name-text`),
        id: saved[n - 1] ? saved[n - 1].id : null,
        saved: Boolean(saved[n - 1]),          // false once shuffled
        imageIndex: savedPicture(n, n === 1 ? firstPicture : secondPicture)
    }));

    // Suggested names: a random legend's first name with a random legend's last name
    // (sometimes they match, and you get the real legend). A blank field races under
    // its suggestion; the shuffle button picks a new one.
    const legends = JSON.parse(document.getElementById('legend-names').textContent);
    const pick = list => list[Math.floor(Math.random() * list.length)];

    function randomName(taken) {
        for (;;) {
            const name = `${pick(legends.first)} ${pick(legends.last)}`;
            if (!taken.includes(name)) {
                return name;
            }
        }
    }

    function nameOf(player) {
        return player.name.value.trim() || player.name.placeholder;
    }

    function suggestName(player) {
        const others = players.filter(other => other !== player).map(nameOf);
        player.name.placeholder = randomName(others);
        showName(player);
    }

    // a long name scrolls (like the team) until you click in to type, where the card shows it
    // in a row; where it's the card's big title, a long one shrinks to fit its line instead
    function showName(player) {
        if (player.nameShown) {
            setMarquee(player.nameShown, nameOf(player));
            fitMarquee(player.nameShown);
        }
        fitPlayerName(player);
    }
    const measure = document.createElement('canvas').getContext('2d');
    function fitPlayerName(player) {
        const input = player.name;
        if (!input.classList.contains('setup-name-input')) return;
        input.style.fontSize = '';
        const style = getComputedStyle(input);
        const room = input.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
        const text = input.value || input.placeholder;
        let size = parseFloat(style.fontSize);
        while (size > 15 && room > 0) {
            measure.font = `${style.fontWeight} ${size}px ${style.fontFamily}`;
            if (measure.measureText(text).width <= room) break;
            size -= 1;
        }
        input.style.fontSize = `${size}px`;
    }


    // Each player also gets a car number (one no real driver has, and not the other
    // player's), an age and a country: any flag there is an emoji for. The shuffle button
    // rolls all of them again with the name.
    const realNumbers = new Set(JSON.parse(document.getElementById('real-numbers').textContent));
    const COUNTRIES = ('AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BV BW BY BZ '
        + 'CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR '
        + 'GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO JP '
        + 'KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ '
        + 'NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW '
        + 'SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV TW TZ '
        + 'UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS YE YT ZA ZM ZW').split(' ');
    const flagOf = code => String.fromCodePoint(...[...code].map(letter => 0x1F1E6 + letter.charCodeAt(0) - 65));
    // the number's field is exactly as wide as its digits, so "#5" has no gap after it
    const fitNumber = player => {
        player.numberText.style.width = `${Math.max(1, player.numberText.value.length)}ch`;
    };
    // the flag and the country's name: "🇧🇩 Bangladesh"
    const codeOfFlag = flag => (flag ? [...flag].map(letter => String.fromCharCode(letter.codePointAt(0) - 0x1F1E6 + 65)).join('') : '');
    const showCountry = player => {
        const name = countryOfFlag(player.flag);
        setMarquee(player.flagText, player.flag ? withFlag(player.flag, name || '') : '');   // a long name scrolls
        if (player.countryMenu) player.countryMenu.value = codeOfFlag(player.flag);
    };
    // every country by name, for the menu a click on a player's country opens
    const COUNTRY_MENU = COUNTRIES.map(code => [code, countryOfFlag(flagOf(code))]).filter(([, name]) => name)
        .sort((a, b) => a[1].localeCompare(b[1]));
    // a team, made up from racing talk (the server's words, the ones the saved players got theirs from)
    const teamWords = JSON.parse(document.getElementById('team-words')?.textContent || '{"words": ["Flat Out"], "kinds": ["Racing"]}');
    const randomTeam = () => `${pick(teamWords.words)} ${pick(teamWords.kinds)}`;
    const teamOf = player => (player.teamText ? player.teamText.value.trim() || player.teamText.placeholder : '');
    // what the field shows when it isn't being typed in: the team, scrolling if it's long
    const showTeam = player => {
        if (!player.teamShown) return;
        setMarquee(player.teamShown, teamOf(player));
        fitMarquee(player.teamShown);
    };
    function rollDriver(player) {
        const taken = players.filter(other => other !== player).map(other => other.number);
        do {
            player.number = Math.floor(Math.random() * 100);
        } while (realNumbers.has(player.number) || taken.includes(player.number));
        player.age = 18 + Math.floor(Math.random() * 28);          // 18 to 45
        player.flag = flagOf(pick(COUNTRIES));
        player.numberText.value = player.number;
        player.ageText.value = player.age;
        fitNumber(player);
        showCountry(player);
        if (player.teamText) {
            player.teamText.value = '';
            player.teamText.placeholder = randomTeam();
            showTeam(player);
        }
    }

    // a saved player's card, as it was left
    function showSaved(player, card) {
        player.name.value = card.name;
        player.name.placeholder = card.name;           // a cleared name goes back to it
        player.number = card.number;
        player.age = card.age;
        player.flag = card.flag;
        player.home = card.home || null;               // a hometown, if one was saved with this country
        player.numberText.value = card.number;
        player.ageText.value = card.age;
        fitNumber(player);
        showCountry(player);
        if (player.teamText) {
            player.teamText.value = card.team || '';
            player.teamText.placeholder = card.team || randomTeam();
            showTeam(player);
        }
        showName(player);
    }

    // What's changed on a saved player is saved a moment later (so typing doesn't send every
    // letter). What the server won't take, the other player's name or an AI driver's, comes
    // back as it was, with a shake.
    const cardOf = player => ({ name: nameOf(player), number: player.number, age: player.age, flag: player.flag,
        team: teamOf(player), picture: PROFILE_IMAGES[player.imageIndex] });
    const saveTimers = new Map();
    const shake = field => {
        field.classList.remove('is-wrong');
        void field.offsetWidth;                    // lets the shake play again
        field.classList.add('is-wrong');
    };
    function save(player) {
        if (!player.saved) return;
        clearTimeout(saveTimers.get(player));
        saveTimers.set(player, setTimeout(async () => {
            const sent = cardOf(player);
            try {
                const answer = await postJSON(`/api/players/${player.id}`, sent);
                const kept = answer.player;
                if (!kept || !player.saved) return;
                if (kept.name !== sent.name && nameOf(player) === sent.name) {
                    player.name.value = kept.name;
                    player.name.placeholder = kept.name;
                    showName(player);
                    shake(player.name);
                }
                if (kept.number !== sent.number && player.number === sent.number) {
                    player.number = kept.number;
                    player.numberText.value = kept.number;
                    fitNumber(player);
                    shake(player.numberText);
                }
            } catch (error) {
                console.error('Could not save the player:', error);
            }
        }, 300));
    }

    // The number and the age can be typed over, like the name. A number has to be free (0 to
    // 99, no real driver's, not the other player's) and an age 16 to 80; anything else puts
    // back what was there. Clicking the flag deals another country.
    function typed(player, field, key, allowed) {
        field.addEventListener('focus', () => field.select());
        field.addEventListener('keydown', event => {
            if (event.key === 'Enter') {
                field.blur();
            }
        });
        field.addEventListener('change', () => {
            const value = /^\d{1,2}$/.test(field.value.trim()) ? Number(field.value) : NaN;
            if (allowed(value)) {
                player[key] = value;
                save(player);
            } else {
                shake(field);
            }
            field.value = player[key];
        });
    }

    // Clicking a picture cycles through the profile images
    players.forEach(player => {
        player.picture.style.backgroundImage = profileUrl(PROFILE_IMAGES[player.imageIndex]);
        player.picture.addEventListener('click', () => {
            player.imageIndex = (player.imageIndex + 1) % PROFILE_IMAGES.length;
            player.picture.style.backgroundImage = profileUrl(PROFILE_IMAGES[player.imageIndex]);
            save(player);
        });
        // one shuffle deals the whole card again: a picture (not the other player's), the number,
        // the country, the name, the age and the team; someone new, for this race only
        player.shuffle.addEventListener('click', () => {
            player.saved = false;
            player.home = null;
            clearTimeout(saveTimers.get(player));
            player.shuffle.title = 'Shuffle: a new driver for this race only (not recorded). Reload for your saved driver.';
            const other = players.find(item => item !== player);
            do {
                player.imageIndex = Math.floor(Math.random() * PROFILE_IMAGES.length);
            } while (other && player.imageIndex === other.imageIndex);
            player.picture.style.backgroundImage = profileUrl(PROFILE_IMAGES[player.imageIndex]);
            player.name.value = '';
            suggestName(player);
            rollDriver(player);
        });
        typed(player, player.numberText, 'number', value => value >= 0 && value <= 99 && !realNumbers.has(value)
            && !players.some(other => other !== player && other.number === value));
        ['input', 'change'].forEach(kind => player.numberText.addEventListener(kind, () => fitNumber(player)));
        typed(player, player.ageText, 'age', value => value >= 16 && value <= 80);
        // the country: a click opens the system's menu of every country (it lies over the row,
        // unseen, so the row looks as it did and the menu is the Mac's own)
        player.countryMenu = el('select', 'setup-country-menu');
        player.countryMenu.setAttribute('aria-label', player.flagText.getAttribute('aria-label') || 'Country');
        player.countryMenu.title = 'Click to choose a country';
        COUNTRY_MENU.forEach(([code, name]) => {
            const option = el('option', '', `${flagOf(code)} ${name}`);
            option.value = code;
            player.countryMenu.append(option);
        });
        player.countryMenu.value = codeOfFlag(player.flag);
        player.flagText.tabIndex = -1;                 // the menu takes the keyboard in its place
        player.flagText.removeAttribute('title');
        player.flagText.parentElement.classList.add('has-menu');
        player.flagText.after(player.countryMenu);
        player.countryMenu.addEventListener('change', () => {
            if (!player.countryMenu.value) return;
            player.flag = flagOf(player.countryMenu.value);
            player.home = null;                        // another country: the hometown goes
            showCountry(player);
            save(player);
        });
        player.teamText?.addEventListener('keydown', event => {
            if (event.key === 'Enter') player.teamText.blur();
        });
        player.teamText?.addEventListener('blur', () => showTeam(player));
        player.teamText?.addEventListener('change', () => save(player));

        player.name.addEventListener('blur', () => showName(player));
        player.name.addEventListener('change', () => save(player));
        player.name.addEventListener('input', () => fitPlayerName(player));
        player.name.addEventListener('keydown', event => {
            if (event.key === 'Enter') {
                startRace();
            }
        });
    });

    // Track picker: one choice at a time, remembered for next time. The globe
    // spins on Random and turns to show where a chosen track is.
    const trackOptions = [...document.querySelectorAll('.track-option')];
    const trackMarkers = trackOptions
        .filter(option => option.dataset.lat)
        .map(option => ({ id: option.dataset.track, short: option.dataset.short, lat: Number(option.dataset.lat), lon: Number(option.dataset.lon) }));
    const globe = createGlobe(document.getElementById('globe'), document.getElementById('globe-earth'),
        document.getElementById('globe-hit'), trackMarkers, id => chooseTrack(id));
    let chosenTrack = localStorage.getItem('track') || 'random';

    // The locate button shows where you are on the globe. Once you've allowed it, it comes
    // back by itself next time (the location never leaves the browser).
    const locateButton = document.getElementById('globe-locate');
    if (!navigator.geolocation) {
        locateButton.hidden = true;
    }
    function locate(quietly) {
        locateButton.dataset.state = 'finding';
        globe.locate(quietly)
            .then(() => {
                locateButton.dataset.state = 'on';
                locateButton.title = 'Show where you are';
                localStorage.setItem('showLocation', 'true');
            })
            .catch(() => {
                locateButton.dataset.state = 'off';
                locateButton.title = 'Location is off. Allow it for this site in Safari to see where you are.';
                localStorage.removeItem('showLocation');
            });
    }
    locateButton.addEventListener('click', () => locate(false));
    if (localStorage.getItem('showLocation') === 'true') {
        locate(true);
    }
    // The backdrop shows the chosen circuit; on Random it moves on through every track
    const circuitOf = option => ({
        outline: option.querySelector('svg path').getAttribute('d'),
        start: option.dataset.start.split(',').map(Number),
        direction: option.dataset.direction
    });
    const circuits = trackOptions.filter(option => option.dataset.start).map(circuitOf);
    let circuitTimer = null;
    let cycleIndex = Math.floor(Math.random() * circuits.length);
    function cycleCircuit() {
        cycleIndex = (cycleIndex + 1) % circuits.length;
        backdrop.setTrack(circuits[cycleIndex]);
    }

    // The tiles scroll inside the track card: three rows show, with the tops of the next row
    // peeking where there are more (and, like every scrolling area, a fade at an edge with more beyond it)
    const trackBox = document.querySelector('.track-options');
    const TRACK_ROWS = 3, TRACK_PEEK = 18, TRACK_PAD = 6;      // rows shown, how much of the next one, and the box's padding
    function sizeTrackBox() {
        if (!trackBox || !trackOptions[0] || !trackOptions[0].offsetHeight) return;
        // where each row starts, from the box's top (the rows aren't all one height)
        const top = trackBox.getBoundingClientRect().top - trackBox.scrollTop;
        const rows = [...new Set(trackOptions.map(tile => Math.round(tile.getBoundingClientRect().top - top)))].sort((a, b) => a - b);
        // down to the tops of the row after the last one shown; with no more rows, as tall as it likes
        trackBox.style.setProperty('--rows-height', rows.length > TRACK_ROWS ? `${rows[TRACK_ROWS] + TRACK_PEEK}px` : 'none');
        fadeScrollArea(trackBox);
    }
    // a tile chosen from somewhere else (the globe, the last race's track) is brought into view
    function revealTrack(option) {
        const box = trackBox.getBoundingClientRect(), tile = option.getBoundingClientRect();
        if (tile.top < box.top + TRACK_PAD) trackBox.scrollBy({ top: tile.top - box.top - TRACK_PAD, behavior: 'smooth' });
        else if (tile.bottom > box.bottom - TRACK_PAD) trackBox.scrollBy({ top: tile.bottom - box.bottom + TRACK_PAD, behavior: 'smooth' });
    }
    if (trackBox) {
        new ResizeObserver(sizeTrackBox).observe(trackOptions[0]);
        sizeTrackBox();
    }

    // How many tracks Random picks from: the ones the chosen mode races at
    const tracksToPick = () => trackOptions.filter(option => option.dataset.track !== 'random' && !option.disabled).length;

    function chooseTrack(id) {
        if (!trackOptions.some(option => option.dataset.track === id && !option.disabled)) {
            id = 'random';
        }
        chosenTrack = id;
        trackOptions.forEach(option => option.setAttribute('aria-checked', String(option.dataset.track === id)));
        const option = trackOptions.find(o => o.dataset.track === id);
        if (option && trackBox) revealTrack(option);
        clearInterval(circuitTimer);
        if (id === 'random') {
            cycleCircuit();
            circuitTimer = setInterval(cycleCircuit, 14000);
            globe.spin();
            document.getElementById('globe-series').textContent = 'World';
            setMarquee(document.getElementById('globe-name'), 'Random track');
            document.getElementById('globe-place').textContent = `Any of ${tracksToPick()} tracks`;
        } else {
            globe.focus(id);
            backdrop.setTrack(circuitOf(option));
            document.getElementById('globe-series').textContent = option.dataset.series;
            setMarquee(document.getElementById('globe-name'), option.dataset.name);
            document.getElementById('globe-place').textContent = option.dataset.place;
        }
    }
    trackOptions.forEach(option => option.addEventListener('click', () => {
        chooseTrack(option.dataset.track);
        showModeLine();
    }));
    document.querySelectorAll('.track-option-place').forEach(place => setMarquee(place, place.textContent.trim()));

    // Race modes (backend/modes.py): the tracks a mode races at stay lit (the rest can't be
    // picked), and a line says how long the race is at the chosen track: its laps and the
    // length of a lap. Sandbox has every track.
    const MODES = JSON.parse(document.getElementById('race-modes').textContent);
    const modeOptions = [...document.querySelectorAll('.mode-option')];
    let chosenMode = 'sandbox';
    // How long a Sandbox race is: the length picked in Settings, or the usual one
    const sandboxLaps = () => Number(localStorage.getItem('sandboxLaps')) || MODES.sandbox.at[Object.keys(MODES.sandbox.at)[0]].laps;
    function showModeLine() {
        const mode = MODES[chosenMode];
        const here = mode.at[chosenTrack];
        const parts = chosenMode === 'sandbox' ? (here ? [`${sandboxLaps()} laps`, lengthText(here.length)] : [mode.distance, `${sandboxLaps()} laps`])
            : !here || chosenMode === 'endurance' ? [mode.distance, mode.rules]
            : [`${here.laps} laps`, lengthText(here.length), mode.rules];
        document.getElementById('mode-line').textContent = parts.join(' · ');
    }
    function chooseMode(id) {
        chosenMode = MODES[id] ? id : 'sandbox';
        const { tracks } = MODES[chosenMode];
        localStorage.setItem('mode', chosenMode);
        modeOptions.forEach(option => option.setAttribute('aria-checked', String(option.dataset.mode === chosenMode)));
        // only the mode's own tracks are shown (Random always)
        trackOptions.forEach(option => {
            const other = Boolean(tracks) && option.dataset.track !== 'random' && !tracks.includes(option.dataset.track);
            option.disabled = other;
            option.hidden = other;
        });
        // Random says how many it picks from, and so does the card's foot
        const randomPlace = document.querySelector('.track-option[data-track="random"] .track-option-place');
        if (randomPlace) setMarquee(randomPlace, `${tracksToPick()} tracks`);
        const trackCount = document.getElementById('track-count');
        if (trackCount) trackCount.textContent = `${tracksToPick()} tracks`;
        // The tiles in order, one after another: Random, then the tracks the mode races at, then
        // the ones it doesn't (dimmed), each lot in the picker's own order (the ovals, the Grand
        // Prix circuits by the season, the made-up ones)
        if (trackBox) {
            trackBox.append(...trackOptions.filter(option => !option.disabled), ...trackOptions.filter(option => option.disabled));
            trackBox.scrollTop = 0;
            sizeTrackBox();
        }
        chooseTrack(chosenTrack);        // falls back to Random if the mode doesn't race there
        showModeLine();
    }
    modeOptions.forEach(option => option.addEventListener('click', () => {
        showSettings(false);
        showHomeBoard(false);
        showDrivers(false);
        chooseMode(option.dataset.mode);
    }));
    chooseMode(localStorage.getItem('mode'));

    // Settings: the gear at the end of the mode switch puts them in the track picker's place.
    // They are the dashboard's own switches (kept in the browser), set here before the race.
    const settingsButton = document.getElementById('settings-button');
    const boardButton = document.getElementById('board-button');
    // Settings and the leaderboard each take the track picker's place; one at a time
    const driversButton = document.getElementById('drivers-button');
    const covering = () => [settingsButton, boardButton, driversButton].some(button => button && button.getAttribute('aria-pressed') === 'true');
    function cover() {
        document.querySelector('.mode-picker').classList.toggle('shows-settings', covering());   // the mode isn't lit meanwhile
        const stack = document.getElementById('picker-stack');
        stack.classList.toggle('shows-settings', covering());
        // they don't need the players: the open card grows up over the players' place, and nothing else moves
        const playersBox = document.querySelector('.players');
        if (playersBox) {
            stack.style.setProperty('--lift', covering() ? `${playersBox.offsetHeight + parseFloat(getComputedStyle(stack.parentElement).rowGap || 0)}px` : '0px');
            playersBox.classList.toggle('is-covered', covering());
        }
    }
    // Settings shows where RS24 is made, as the globe's blue dot, with nothing under it but the
    // coordinates
    const STUDIO = { lat: 44.60114, lon: -109.52514 };
    function showSettings(on) {
        if (on) {
            showHomeBoard(false);
            showDrivers(false);
        }
        const was = settingsButton.getAttribute('aria-pressed') === 'true';
        settingsButton.setAttribute('aria-pressed', String(on));
        document.getElementById('settings-card').hidden = !on;
        cover();
        if (on && !was) {
            globe.pin(STUDIO);
            document.getElementById('globe-series').hidden = true;
            document.getElementById('globe-place').hidden = true;
            setMarquee(document.getElementById('globe-name'), '44.60114° N, 109.52514° W');
        } else if (!on && was) {
            document.getElementById('globe-series').hidden = false;
            document.getElementById('globe-place').hidden = false;
            globe.pin(null);
            chooseTrack(chosenTrack);          // the ornament and the globe back on the track picked
        }
    }
    function showHomeBoard(on) {
        if (!boardButton) return;   // a page from before the leaderboard was here
        if (on) {
            showSettings(false);
            showDrivers(false);
        }
        const was = boardButton.getAttribute('aria-pressed') === 'true';
        boardButton.setAttribute('aria-pressed', String(on));
        document.getElementById('home-board-card').hidden = !on;
        cover();
        if (on && !was) {
            globe.setMarkers(trackMarkers, id => showTrackCard(id));   // a track's pin opens its card
        } else if (!on && was) {
            closeBoardDetail();
            globe.setMarkers(trackMarkers, id => chooseTrack(id));
        }
        if (on) {
            getJSON('/api/leaderboard')
                .then(board => renderBoard(board, null, { note: 'home-board-note', podium: 'home-board-podium', body: 'home-board-body', more: 'home-board-more' }))
                .catch(() => { document.getElementById('home-board-note').textContent = "Couldn't load the leaderboard."; });
        }
    }
    // Drivers: everyone's card, small, in groups; the two players here first, as they're set now
    function miniPhoto(driver, picture) {
        const photo = el('span', 'dc-mini-photo');
        if (driver.portrait) {
            const image = el('img');
            image.src = driver.portrait.url;
            image.alt = '';
            image.loading = 'lazy';
            image.style.objectPosition = driver.portrait.focus || '50% 25%';
            if (driver.portrait.zoom) {
                image.style.transform = `scale(${driver.portrait.zoom})`;
                image.style.transformOrigin = driver.portrait.origin || '50% 30%';
            }
            photo.append(image);
        } else if (picture) {
            photo.style.backgroundImage = profileUrl(picture);
        } else {
            photo.textContent = initialsOf(driver.name);
        }
        return photo;
    }
    // A tile: the name, then the number and team
    function miniCard(driver, picture) {
        const card = el('button', 'dc-mini');
        card.type = 'button';
        const sub = [driver.number !== null && driver.number !== undefined ? `#${driver.number}` : '', driver.team].filter(Boolean).join(' · ');
        // two lines; where they're from is on their card
        card.append(miniPhoto(driver, picture), scrollingName('dc-mini-name', driver.name),
            scrollingName('dc-mini-sub', sub || 'No team yet'));
        return card;
    }
    // Cards: each driver as the card the players edit on this screen, in view mode: the picture
    // in its ring with the number under it; the name big with the age; then Country and Team
    function regCard(driver, picture, slot) {
        const card = el('button', `dc-reg${slot ? ` player-${slot}` : ''}`);
        card.type = 'button';
        const side = el('span', 'dc-reg-side');
        const photo = miniPhoto(driver, picture);
        photo.className = 'dc-reg-photo';
        side.append(photo, el('span', 'dc-reg-number', driver.number !== null && driver.number !== undefined ? String(driver.number) : ''));
        const details = el('span', 'dc-reg-details');
        const nameLine = el('span', 'dc-reg-name-line');
        nameLine.append(scrollingName('dc-reg-name', driver.name));
        if (driver.age) {
            const age = el('span', 'dc-reg-age');
            age.append(el('span', 'dc-reg-age-word', 'Age'), el('span', 'dc-reg-age-value', String(driver.age)));
            nameLine.append(age);
        }
        const form = el('span', 'dc-reg-form');
        const row = (label, value) => {
            const line = el('span', 'dc-reg-row');
            line.append(el('span', 'dc-reg-label', label), scrollingName('dc-reg-value', value));
            return line;
        };
        const country = driver.country || countryOfFlag(driver.flag);
        form.append(row('Country', driver.flag ? withFlag(driver.flag, country || '') : country || '–'), row('Team', driver.team || 'No team yet'));
        details.append(nameLine, form);
        card.append(side, details);
        return card;
    }
    let driversView = localStorage.getItem('driversView') === 'cards' ? 'cards' : 'grid';
    let driversShown = [];
    // RS24's own first (the players, then the drivers from the films: their stats and records are
    // made here), then the two real series
    const DRIVER_GROUPS = [['rs24', 'RS24'], ['f1', 'Formula 1'], ['cup', 'NASCAR Cup Series']];
    // "Martin Truex Jr." sorts as Truex: the last name, leaving out Jr. and the like, then the first
    const SUFFIXES = new Set(['jr', 'jr.', 'sr', 'sr.', 'ii', 'iii', 'iv']);
    const sortName = name => {
        const words = name.trim().split(/\s+/);
        const kept = words.filter(word => !SUFFIXES.has(word.toLowerCase()));
        const last = kept.length > 1 ? kept[kept.length - 1] : kept[0] || name;
        return `${last} ${kept.slice(0, -1).join(' ')}`.toLocaleLowerCase();
    };
    const inGroup = (driver, group) => (group === 'rs24' ? driver.group === 'players' || driver.group === 'film' : driver.group === group);
    function renderDrivers(list) {
        driversShown = list;
        const box = document.getElementById('home-drivers-list');
        const make = driversView === 'cards' ? regCard : miniCard;
        box.classList.toggle('is-cards', driversView === 'cards');
        document.querySelectorAll('.drivers-view .mini-option').forEach(option =>
            option.setAttribute('aria-pressed', String(option.dataset.view === driversView)));
        const here = players.map(player => ({ player, name: nameOf(player) }));
        const sections = DRIVER_GROUPS.map(([group, title]) => {
            const section = el('section', 'dc-group');
            section.append(el('h3', 'dc-group-title', title));
            const grid = el('div', driversView === 'cards' ? 'dc-grid is-cards' : 'dc-grid');
            // each group A to Z by last name (then first name)
            const entries = [];
            if (group === 'rs24') {
                // the two set up here, as they are now (opening one shows their record under this name)
                here.forEach(({ player, name }, index) => {
                    const known = list.find(driver => driver.name === name) || {};
                    entries.push({ name, card: () => make({ ...known, name, number: player.number, team: teamOf(player), flag: player.flag,
                        age: player.age, races: known.races || 0 }, PROFILE_IMAGES[player.imageIndex], index + 1) });
                });
            }
            list.filter(driver => inGroup(driver, group) && !(group === 'rs24' && here.some(item => item.name === driver.name)))
                .forEach(driver => entries.push({ name: driver.name, card: () => make(driver, driver.picture) }));
            entries.sort((a, b) => sortName(a.name).localeCompare(sortName(b.name)))
                .forEach(({ name, card }) => {
                    const element = card();
                    element.addEventListener('click', () => showDriverDetail(name));
                    grid.append(element);
                });
            section.append(grid);
            // the group's name and how many drivers are in it: "FORMULA 1  26"
            section.querySelector('.dc-group-title').append(el('span', 'dc-group-count', grid.childElementCount));
            return grid.childElementCount ? section : null;          // a group with nobody in it isn't shown
        }).filter(Boolean);
        box.replaceChildren(...sections);
        fitNames(box);
        const count = document.getElementById('home-drivers-count');
        if (count) count.textContent = `${box.querySelectorAll('.dc-mini, .dc-reg').length} drivers`;
    }
    // The globe in the Drivers tab: a pin where each driver is from (the players at their country's
    // middle), and a click on one opens that driver. The ornament under it names who's picked.
    let driverCountries = {};
    const extraFor = name => {
        const player = players.find(item => nameOf(item) === name);
        return player ? { number: player.number, age: player.age, flag: player.flag, team: teamOf(player), picture: PROFILE_IMAGES[player.imageIndex] } : {};
    };
    function driverPins(list) {
        const here = players.map(player => ({ name: nameOf(player), flag: player.flag,
            home: player.home || { coords: driverCountries[codeOfFlag(player.flag)] } }));
        // the label: the last name, and under it the hometown (or the country, for a player without one)
        return [...here, ...list.filter(driver => !here.some(item => item.name === driver.name))]
            .filter(driver => driver.home && driver.home.coords)
            .map(driver => ({ id: driver.name, short: splitName(driver.name).last, sub: driver.home.place || countryOfFlag(driver.flag),
                lat: driver.home.coords[0], lon: driver.home.coords[1] }));
    }
    function showGlobeDriver(card) {
        document.getElementById('globe-series').textContent = card ? (card.series ? card.series.replace(' Series', '') : 'Player') : 'Drivers';
        // nobody picked: how many drivers, and from how many countries
        const here = players.map(player => ({ name: nameOf(player), flag: player.flag }));
        const flags = new Set([...here, ...driversShown.filter(driver => !here.some(item => item.name === driver.name))]
            .map(driver => driver.flag).filter(Boolean));
        setMarquee(document.getElementById('globe-name'), card ? card.name : `${driverPins(driversShown).length} drivers`);
        document.getElementById('globe-place').textContent = card
            ? (card.home && card.home.place) || countryOfFlag(card.flag) || ''
            : `from ${flags.size} ${flags.size === 1 ? 'country' : 'countries'}`;
    }

    // One driver, opened in place in the Drivers glass: two panes, the picture and who they are on
    // the left, the records on the right; the globe turns to where they're from
    async function showDriverDetail(name) {
        const extra = extraFor(name);
        const card = await fetchDriverCard(name, extra);
        if (!card) return;
        document.getElementById('home-drivers-card').classList.add('shows-detail');
        fillDriverDetail(document.getElementById('home-driver-detail'), card, extra, 'Drivers', closeDriverDetail);
        globe.focus(name);
        showGlobeDriver(card);
    }

    // The Leaderboard tab opens a driver the same way, in its own glass, and goes back to the board
    // (or, opened from a track's card, back to the track)
    let boardTrack = null;          // the track whose card the Leaderboard glass shows: { id, short }
    async function showBoardDetail(name, extra) {
        const card = await fetchDriverCard(name, extra);
        if (!card) return;
        const from = boardTrack;
        document.getElementById('home-board-card').classList.add('shows-detail');
        fillDriverDetail(document.getElementById('home-board-detail'), card, extra, from ? from.short : 'Leaderboard',
            from ? () => showTrackCard(from.id) : closeBoardDetail);
    }
    // On the Leaderboard tab the globe's pins open the tracks' cards, in the same glass
    async function showTrackCard(id) {
        let track = null;
        try {
            track = await getJSON(`/api/track/${encodeURIComponent(id)}`);
        } catch (error) {
            console.error(`Couldn't open the track's card:`, error);
        }
        if (!track || track.error || boardButton.getAttribute('aria-pressed') !== 'true') return;
        boardTrack = { id: track.id, short: track.short };
        document.getElementById('home-board-card').classList.add('shows-detail');
        const box = document.getElementById('home-board-detail');
        const back = el('button', 'dc-back');
        back.type = 'button';
        back.replaceChildren(icon('chevron.backward'));
        back.append('Leaderboard');
        back.addEventListener('click', closeBoardDetail);
        box.replaceChildren(back, trackCardBody(track));
        box.hidden = false;
        fitNames(box);
        globe.focus(track.id);
        document.getElementById('globe-series').textContent = track.series;
        setMarquee(document.getElementById('globe-name'), track.name);
        document.getElementById('globe-place').textContent = track.location;
    }
    function closeBoardDetail() {
        const detail = document.getElementById('home-board-detail');
        if (!detail || detail.hidden) return;
        detail.hidden = true;
        detail.replaceChildren();
        document.getElementById('home-board-card').classList.remove('shows-detail');
        if (boardTrack) {
            boardTrack = null;
            chooseTrack(chosenTrack);          // the globe and the ornament back on the track picked for the race
        }
    }
    openDriverInPlace = (name, extra, opener) => {
        if (!opener.closest('#home-board-card') || !document.getElementById('home-board-detail')) return false;
        showBoardDetail(name, extra);
        return true;
    };
    function closeDriverDetail() {
        const detail = document.getElementById('home-driver-detail');
        if (!detail || detail.hidden) return;
        detail.hidden = true;
        detail.replaceChildren();
        document.getElementById('home-drivers-card').classList.remove('shows-detail');
        globe.spin();
        showGlobeDriver(null);
    }

    function showDrivers(on) {
        if (!driversButton) return;
        if (on) {
            showSettings(false);
            showHomeBoard(false);
        }
        const was = driversButton.getAttribute('aria-pressed') === 'true';
        driversButton.setAttribute('aria-pressed', String(on));
        document.getElementById('home-drivers-card').hidden = !on;
        cover();
        if (on) {
            getJSON('/api/drivers').then(data => {
                driverCountries = data.countries || {};
                renderDrivers(data.drivers || []);
                globe.setMarkers(driverPins(data.drivers || []), name => showDriverDetail(name));
                globe.spin();
                showGlobeDriver(null);
            }).catch(() => renderDrivers([]));
        } else if (was) {
            // back to the tracks: their pins, and the track that was picked
            closeDriverDetail();
            globe.setMarkers(trackMarkers, id => chooseTrack(id));
            chooseTrack(chosenTrack);
        }
    }
    // A tab button works like a tab bar's: on another tab it opens its own; on its own tab it
    // goes back to the tab's first screen (a driver's card closes, the list scrolls to the top).
    // Picking a mode leaves the tabs.
    const atTop = list => list?.scrollTo({ top: 0, behavior: 'smooth' });
    driversButton?.addEventListener('click', () => {
        if (driversButton.getAttribute('aria-pressed') !== 'true') {
            showDrivers(true);
        } else {
            closeDriverDetail();
            atTop(document.getElementById('home-drivers-list'));
        }
    });
    document.querySelectorAll('.drivers-view .mini-option').forEach(option => option.addEventListener('click', () => {
        driversView = option.dataset.view;
        localStorage.setItem('driversView', driversView);
        renderDrivers(driversShown);
    }));
    settingsButton.addEventListener('click', () => {
        if (settingsButton.getAttribute('aria-pressed') !== 'true') showSettings(true);
    });
    boardButton?.addEventListener('click', () => {
        if (boardButton.getAttribute('aria-pressed') !== 'true') {
            showHomeBoard(true);
        } else {
            closeBoardDetail();
            atTop(document.querySelector('#home-board-card .home-board-scroll'));
        }
    });
    document.querySelectorAll('.setting .mini-switch').forEach(group => {
        // an on/off setting is kept as "true" or "false"; one with a default (the race length) as its value
        const now = () => group.dataset.default ? localStorage.getItem(group.dataset.setting) || group.dataset.default
            : String(localStorage.getItem(group.dataset.setting) === 'true');
        const show = () => group.querySelectorAll('.mini-option').forEach(option =>
            option.setAttribute('aria-pressed', String(option.dataset.value === now())));
        group.addEventListener('click', event => {
            const option = event.target.closest('.mini-option');
            if (option) {
                localStorage.setItem(group.dataset.setting, option.dataset.value);
                show();
                showModeLine();
                if (group.dataset.setting === 'glass') {
                    document.documentElement.dataset.glass = option.dataset.value;   // every window at once
                }
            }
        });
        show();
    });

    // Settings' switches (God mode, the front row): on or off, kept as "on" or "off"
    const toggleOn = key => ['on', 'front'].includes(localStorage.getItem(key));
    document.querySelectorAll('.setting-toggle[data-toggle]').forEach(toggle => {
        const show = () => toggle.setAttribute('aria-checked', String(toggleOn(toggle.dataset.toggle)));
        toggle.addEventListener('click', () => {
            localStorage.setItem(toggle.dataset.toggle, toggleOn(toggle.dataset.toggle) ? 'off' : 'on');
            show();
            if (toggle.dataset.toggle === 'god') {
                showGod();
                homeSky();                    // the home screen's sky follows God mode on and off
            }
        });
        show();
    });
    // God mode: its controls stay in view, dimmed and out of reach while it's off; each is kept as it's changed
    const godBox = document.getElementById('god-settings');
    function showGod() {
        if (!godBox) return;
        const on = toggleOn('god');
        godBox.classList.toggle('is-off', !on);
        godBox.querySelectorAll('select, button').forEach(control => { control.disabled = !on; });
    }
    document.querySelectorAll('select[data-god]').forEach(select => {
        const key = `god${select.dataset.god[0].toUpperCase()}${select.dataset.god.slice(1)}`;
        select.value = localStorage.getItem(key) || '';
        if (select.selectedIndex < 0) select.value = '';
        select.addEventListener('change', () => {
            localStorage.setItem(key, select.value);
            homeSky();                        // seen at once behind the home screen
            if (select.value === 'earthquake') {
                // an earthquake is a moment: the home screen shakes once to show it
                document.documentElement.classList.add('quake');
                setTimeout(() => document.documentElement.classList.remove('quake'), 4200);
            }
        });
    });
    showGod();
    // what God mode asks of the next race, or nothing while it's off
    function godRequest() {
        if (!toggleOn('god')) return undefined;
        const time = localStorage.getItem('godTime');
        return {
            weather: localStorage.getItem('godWeather') || null,
            time: time === null || time === '' ? null : Number(time),
            sky: localStorage.getItem('godSky') || null,
            front_row: toggleOn('godFrontRow')
        };
    }

    // the saved players as they were left (a missing one is dealt, like a shuffle)
    players.forEach((player, i) => saved[i] && showSaved(player, saved[i]));
    players.filter(player => !player.saved).forEach(player => {
        suggestName(player);
        rollDriver(player);
    });
    // the names re-fit when the window changes or the fonts arrive
    window.addEventListener('resize', () => players.forEach(fitPlayerName));
    if (document.fonts) document.fonts.ready.then(() => players.forEach(player => { showName(player); showTeam(player); }));

    async function startRace() {
        players.forEach((player, i) => {
            localStorage.setItem(`player${i + 1}Picture`, PROFILE_IMAGES[player.imageIndex]);
        });
        localStorage.setItem('track', chosenTrack);

        try {
            // the mode sets how long the race is; on Random the server picks one of the mode's tracks
            const data = await postJSON('/initialize_race', {
                player1_name: nameOf(players[0]),
                player2_name: nameOf(players[1]),
                ...Object.fromEntries(players.flatMap((player, i) => [
                    [`player${i + 1}_number`, player.number], [`player${i + 1}_age`, player.age], [`player${i + 1}_flag`, player.flag],
                    [`player${i + 1}_team`, teamOf(player)], [`player${i + 1}_picture`, PROFILE_IMAGES[player.imageIndex]],
                    // a saved player's race goes on their record; a shuffled one's doesn't
                    [`player${i + 1}_id`, player.saved ? player.id : null]])),
                track: chosenTrack,
                mode: chosenMode,
                // ?sky=eclipse (bloodmoon, meteors, aurora, rainbow, earthquake, surge) on the address asks for that one, for a look at it
                sky: new URLSearchParams(location.search).get('sky') || undefined,
                god: godRequest(),
                laps: sandboxLaps()            // only Sandbox goes by it
            });
            if (data.status === 'success') {
                window.location.href = '/home';
            } else {
                alert(data.message || 'Error initializing players.');
            }
        } catch (error) {
            console.error('Error starting the race:', error);
            alert('Could not start the race. Is the server still running?');
        }
    }

    document.getElementById('start-button').addEventListener('click', startRace);
}

// ---------------------------------------------------------------------------
// Dashboard (home.html)
// ---------------------------------------------------------------------------

function initializeHomePage() {
    // A driver opened from a name on the race page opens in the lap panel, in place of the timing,
    // like the weather widget turning to its radar: the race goes on around it, nothing is covered.
    // The back button (or Escape) turns it back to the timing.
    const lapPanel = document.querySelector('.standings-card');
    const raceDetail = document.getElementById('race-driver-detail');
    function closeRaceDetail() {
        if (!raceDetail || raceDetail.hidden) return;
        raceDetail.hidden = true;
        raceDetail.replaceChildren();
        lapPanel.classList.remove('shows-detail');
        lapPanel.style.height = '';
    }
    if (lapPanel && raceDetail) {
        openDriverInPlace = (name, extra) => {
            const back = lapPanel.querySelector('.center-views .mini-option[aria-pressed="true"]');
            if (!lapPanel.classList.contains('shows-detail')) lapPanel.style.height = `${lapPanel.offsetHeight}px`;   // the panel keeps its size
            fetchDriverCard(name, extra).then(card => {
                if (!card) return;
                lapPanel.classList.add('shows-detail');
                raceDetail.classList.remove('is-turning');
                void raceDetail.offsetWidth;
                raceDetail.classList.add('is-turning');
                fillDriverDetail(raceDetail, card, extra, back ? back.textContent.trim() : 'Timing', closeRaceDetail);
            });
            return true;
        };
        document.addEventListener('keydown', event => { if (event.key === 'Escape') closeRaceDetail(); });
        // Settings, from the RS24 menu: in the lap panel as a driver's card is, every one the home
        // screen has. Units and glass take effect as they're picked; the race length and God mode
        // are for the next race, as they are there.
        const openRaceSettings = () => {
            const back = lapPanel.querySelector('.center-views .mini-option[aria-pressed="true"]');
            if (!lapPanel.classList.contains('shows-detail')) lapPanel.style.height = `${lapPanel.offsetHeight}px`;   // the panel keeps its size
            const backButton = el('button', 'dc-back');
            backButton.type = 'button';
            backButton.append(icon('chevron.backward'), back ? back.textContent.trim() : 'Timing');
            backButton.addEventListener('click', closeRaceDetail);
            const setting = (name, words, key, usual, choices, picked) => {
                const row = el('div', 'setting');
                const text = el('p', 'setting-text');
                text.append(el('b', '', name), el('span', '', words));
                const group = el('div', 'mini-switch');
                group.setAttribute('role', 'group');
                group.setAttribute('aria-label', name);
                const show = () => group.querySelectorAll('.mini-option').forEach(option =>
                    option.setAttribute('aria-pressed', String(option.dataset.value === (localStorage.getItem(key) || usual))));
                choices.forEach(([value, label]) => {
                    const option = el('button', 'mini-option', label);
                    option.type = 'button';
                    option.dataset.value = value;
                    option.addEventListener('click', () => {
                        localStorage.setItem(key, value);
                        show();
                        picked(value);
                    });
                    group.append(option);
                });
                show();
                row.append(text, group);
                return row;
            };
            // a switch (God mode, the front row), kept as "on" or "off"
            const isOn = key => ['on', 'front'].includes(localStorage.getItem(key));
            const toggle = (name, words, key, picked = () => {}, kind = 'setting') => {
                const row = el('div', kind);
                const text = el('p', 'setting-text');
                text.append(el('b', '', name), ...(words ? [el('span', '', words)] : []));
                const button = el('button', 'setting-toggle');
                button.type = 'button';
                button.setAttribute('role', 'switch');
                button.setAttribute('aria-label', name);
                button.append(el('span', 'switch'));
                const show = () => button.setAttribute('aria-checked', String(isOn(key)));
                button.addEventListener('click', () => {
                    localStorage.setItem(key, isOn(key) ? 'off' : 'on');
                    show();
                    picked();
                });
                show();
                row.append(text, button);
                return row;
            };
            // a menu of choices (God mode's weather, time of day and sky), the first one "as it comes"
            const menu = (name, key, choices) => {
                const row = el('div', 'setting god-setting');
                const text = el('p', 'setting-text');
                text.append(el('b', '', name));
                const label = el('label', 'pop-up');
                const select = el('select');
                select.setAttribute('aria-label', name);
                choices.forEach(([value, words]) => {
                    const option = el('option', '', words);
                    option.value = value;
                    select.append(option);
                });
                select.value = localStorage.getItem(key) || '';
                if (select.selectedIndex < 0) select.value = '';
                select.addEventListener('change', () => localStorage.setItem(key, select.value));
                label.append(select, icon('chevron.up.chevron.down'));
                row.append(text, label);
                return row;
            };
            const god = el('div', 'god-settings');
            god.append(
                menu('Weather', 'godWeather', [['', 'As forecast'], ...['Sunny', 'Partly Cloudy', 'Cloudy', 'Rain', 'Downpour', 'Thunderstorm', 'Hail',
                    'Typhoon', 'Fog', 'Snow', 'Blizzard', 'Sandstorm', 'Heatwave'].map(kind => [kind, kind])]),
                menu('Time of day', 'godTime', [['', 'As drawn'], ['345', 'Dawn · 5:45'], ['540', 'Morning · 9:00'], ['720', 'Noon · 12:00'],
                    ['1110', 'Golden hour · 18:30'], ['1170', 'Sunset · 19:30'], ['1320', 'Night · 22:00'], ['0', 'Midnight · 0:00']]),
                menu('Sky', 'godSky', [['', 'As it comes'], ['eclipse', 'Solar eclipse'], ['bloodmoon', 'Blood moon'], ['meteors', 'Meteor shower'],
                    ['aurora', 'Aurora'], ['rainbow', 'Rainbow'], ['surge', 'The worst of the weather'], ['earthquake', 'Earthquake']]),
                toggle('Start your cars 1st and 2nd', '', 'godFrontRow', () => {}, 'setting god-setting'));
            const showGod = () => {
                god.classList.toggle('is-off', !isOn('god'));
                god.querySelectorAll('select, button').forEach(control => { control.disabled = !isOn('god'); });
            };
            showGod();
            const about = el('div', 'setting');
            const aboutText = el('p', 'setting-text');
            const build = document.getElementById('menu-panel')?.dataset.build || '';
            aboutText.append(el('b', '', 'About'), el('span', '', `${build ? `${build} · ` : ''}RS24 is a race simulation platform using real-world racer data. Made by An Vu.`));
            const github = el('a', 'setting-link');
            github.append(icon('github'));
            github.title = 'GitHub';
            github.setAttribute('aria-label', 'GitHub');
            github.href = 'https://github.com/an-vu/racesim24';
            github.target = '_blank';
            github.rel = 'noopener';
            about.append(aboutText, github);
            const sheet = el('div', 'race-settings');
            sheet.append(el('h2', 'card-title', 'Settings'),
                setting('Units', 'Auto follows the series: NASCAR in mph and °F, Formula 1 in km/h and °C.', 'units', 'auto',
                    [['auto', 'Auto'], ['us', 'mph · °F'], ['metric', 'km/h · °C']], () => { if (shownData) render(shownData); }),
                setting('Glass', 'The same on every window: clear, so the track shows through, or frosted and darker, so the words stand out.', 'glass', 'clear',
                    [['clear', 'Clear'], ['frosted', 'Frosted']], value => { document.documentElement.dataset.glass = value; }),
                setting('Sandbox race length', 'How many laps the next Sandbox race runs.', 'sandboxLaps', '60',
                    [['30', '30'], ['60', '60'], ['100', '100'], ['267', '267']], () => {}),
                toggle('God mode', 'For staging a demo or a screenshot: the next race\'s weather, time of day and sky, set by hand.', 'god', showGod),
                god, about);
            raceDetail.replaceChildren(backButton, sheet);
            raceDetail.hidden = false;
            lapPanel.classList.add('shows-detail');
            raceDetail.classList.remove('is-turning');
            void raceDetail.offsetWidth;
            raceDetail.classList.add('is-turning');
        };
        document.getElementById('race-settings-button')?.addEventListener('click', openRaceSettings);
    }

    raceMotion.synced = true;            // the cars drive only while laps are being run
    const lookingBack = new URLSearchParams(window.location.search).has('review');     // from the finished screen
    let viewing = null;              // the lap being looked back at with the arrows (its data.lap), or null for now
    let shownData = null;            // what's on screen: the race now, or the lap being looked back at
    const title = document.getElementById('standings-title');
    const feed = document.getElementById('race-feed');
    const autoPlayButton = document.getElementById('autoplay-button');

    const fillStandings = createStandings(document.getElementById('standings-table-body'), [
        COLUMNS.position, COLUMNS.car, COLUMNS.driver, COLUMNS.gap, COLUMNS.sectors, COLUMNS.lastLap, COLUMNS.tire, COLUMNS.fuel
    ]);

    // Places gained or lost on the last lap (or laps) run, shown as arrows
    const lastPlaces = new Map();
    let deltas = new Map();
    let deltasForLap = null;

    // One entry per player car card on the right
    // A switch's state (role="switch")
    const setSwitch = (button, on) => { if (button) button.setAttribute('aria-checked', String(on)); };
    // Whether a player car has Auto-pit on (set up further down, with auto-play)
    const autoPitOn = card => Boolean(autoPitBySlot && autoPitBySlot[card.slot]);

    const playerCards = [...document.querySelectorAll('.player-card')].map((section, i) => {
        const slot = i + 1;
        return {
            number: Number(section.dataset.car),
            section,
            who: document.getElementById(`car-${slot}-who`),
            nameBox: document.getElementById(`car-${slot}-name`),
            first: document.getElementById(`car-${slot}-first`),
            last: document.getElementById(`car-${slot}-last`),
            tires: createTireCar(document.getElementById(`player-car-${slot}-tires`)),
            tireText: document.getElementById(`player-car-${slot}-tire`),
            tireLaps: document.getElementById(`player-car-${slot}-tire-laps`),
            tempText: document.getElementById(`player-car-${slot}-temp`),
            tempState: document.getElementById(`player-car-${slot}-temp-state`),
            fuelBar: document.getElementById(`player-car-${slot}-fuel-bar`),
            fuelText: document.getElementById(`player-car-${slot}-fuel`),
            fuelLaps: document.getElementById(`player-car-${slot}-fuel-laps`),
            radios: document.querySelectorAll(`input[name="strategy${slot}"]`),
            strategy: document.getElementById(`player-car-${slot}-strategy`),
            pitButton: document.getElementById(`player-car-${slot}-pit`),
            pitCost: document.getElementById(`player-car-${slot}-pit-cost`),
            pitAuto: document.getElementById(`player-car-${slot}-pit-auto`),
            autoStrategySwitch: document.getElementById(`player-car-${slot}-autostrategy`),
            autoPitSwitch: document.getElementById(`player-car-${slot}-autopit`),
            slot,
            compound: document.getElementById(`player-car-${slot}-compound`),
            compoundSwitch: document.getElementById(`player-car-${slot}-compounds`),
            window: (root => ({
                root,
                bar: root.querySelector('.pit-window-bar'),
                open: root.querySelector('.pit-window-open'),
                ideal: root.querySelector('.pit-window-ideal'),
                text: root.querySelector('.pit-window-text'),
                later: []
            }))(document.getElementById(`player-car-${slot}-window`)),
            avatar: document.getElementById(`player${slot}-profile`)
        };
    });

    let raceData = null;          // latest state from the server
    let lapInFlight = false;      // stops double clicks from running laps twice
    let feedAlert = '';           // a message that overrides the feed until the next lap
    let lastFeedText = '';
    const pittedThisLap = new Set();
    const warned = new Set();     // low tire/fuel warnings already given this stint

    // ---- Rendering ----

    function render(data) {
        setUnits(data.mode, data.track);
        shownData = data;
        title.replaceChildren(`Lap ${Math.min(data.lap, data.lap_count)}`, el('span', 'status-of', `/${data.lap_count}`));
        renderStatus(data);

        // a lap looked back at brings the places its own lap gained and lost; the race now works them out
        if (data.past) {
            const moved = new Map(Object.entries(data.moved || {}).map(([number, places]) => [Number(number), places]));
            fillStandings(data.cars, { ...timingContext(data.cars), fastest: data.fastest_lap, bestSectors: data.best_sectors, deltas: moved,
                badges: lapBadges(data), finished: data.finished });
        } else if (data.lap !== deltasForLap) {
            deltas = new Map();
            data.cars.forEach((car, index) => {
                if (lastPlaces.has(car.number)) {
                    deltas.set(car.number, lastPlaces.get(car.number) - (index + 1));
                }
                lastPlaces.set(car.number, index + 1);
            });
            deltasForLap = data.lap;
        }

        if (!data.past) {
            fillStandings(data.cars, { ...timingContext(data.cars), fastest: data.fastest_lap, bestSectors: data.best_sectors, deltas,
                badges: lapBadges(data), finished: data.finished });
        }
        renderPlayerCards(data.cars);
        renderBattle(data.battles || [], data.cars || []);
        renderReadouts(data);
        renderBroadcast(data.feed || []);
        renderFeed(data.events || []);
        markNew(data);
        if (data.track) {
            renderTrack(data.track);
            renderScene(data);
            renderMap(data);
        }
        renderLog(data);
        renderBrief(data);
        fitStatus();          // after race control has its notice, which takes some of the room
        if (data.track) {
            renderRadar(data);
        }
        if (centerView === 'trace') {
            loadTrace();
        }
    }

    // Badges for what happened to each car on the lap just run
    function lapBadges(data) {
        const badges = new Map();
        (data.events || []).filter(event => event.car !== null && event.lap === data.lap - 1
            && ['pit', 'crash', 'penalty'].includes(event.kind)).forEach(event => {
            badges.set(event.car, [...(badges.get(event.car) || []), event.kind]);
        });
        return badges;
    }

    // ---- Status bar ----
    // Laps to go, when the race should finish (local time at the track, from the leader's
    // average lap), the air and the track temperature (the sun heats the track, cloud keeps
    // it cooler), the wind, and the humidity.

    // ---- Left side tabs: the wall of widgets, or the feed (the booth and the internet on the race) ----
    const leftStack = document.getElementById('left-stack');
    const feedCard = document.getElementById('left-feed');
    const feedList = document.getElementById('feed-list');
    const sideTabs = [...document.querySelectorAll('.tab[data-side]')];
    const FEED_SHOWN = 80;          // the newest this many
    const short = count => count >= 1e6 ? `${(count / 1e6).toFixed(1)}M` : count >= 1e3 ? `${(count / 1e3).toFixed(count >= 1e5 ? 0 : 1)}K` : String(count);
    let feedCount = -1;

    // the race clock on screen: the leader's time (the cars come sorted, leader first)
    const raceClock = () => {
        const data = shownData || raceData;
        return data && data.cars && data.cars.length ? data.cars[0].total_race_time : 0;
    };

    function feedRow(item) {
        const row = el('li', `feed-item is-${item.kind}${item.reply_to ? ' is-reply' : ''}`);
        const head = el('p', 'feed-head');
        if (item.kind === 'booth') {
            head.append(el('span', 'feed-tag', 'Booth'));
        }
        head.append(scrollingName('feed-who', item.who));
        if (item.kind === 'social' && item.group !== 'fan') {
            row.dataset.group = item.group;
            head.append(icon('checkmark.seal.fill', 'feed-tick'));
        }
        // when: the lap it came on (the local time at the track on hover)
        const when = el('span', 'feed-lap', lapLabel(item.lap));
        when.title = agoLabel(item, raceData && raceData.track).title;
        head.append(when);
        row.append(head, el('p', 'feed-text', item.text));
        if (item.kind === 'social') {
            const meta = el('p', 'feed-meta');
            const counts = el('span', 'feed-counts');
            if (item.reposts) counts.append(icon('arrow.2.squarepath'), short(item.reposts), ' ');
            counts.append(icon('heart'), short(item.likes));
            meta.append(scrollingName('feed-handle', `@${item.handle}`), counts);
            row.append(meta);
        }
        return row;
    }

    // Newest first, a post's replies under it in the order they came. Only what's new is added:
    // the rows already there stay as they are, so their names keep scrolling.
    function renderBroadcast(feed) {
        if (!feedList || feedCard.hidden) {
            return;
        }
        if (feed.length === feedCount) {
            tickAgo(feedList, raceClock());     // nothing new, but the times move on
            return;
        }
        // a live count of everything in the feed so far (it lists the newest of them)
        document.getElementById('feed-count').textContent = feed.length ? `${feed.length.toLocaleString('en-US')} post${feed.length === 1 ? '' : 's'}` : '';
        if (!feed.length) {
            feedCount = 0;
            feedList.replaceChildren(el('li', 'feed-empty', 'Nothing yet.'));
            return;
        }
        if (feedCount <= 0 || feed.length < feedCount) {
            feedList.replaceChildren();             // first time shown: everything from the start
            feedCount = 0;
        }
        const fresh = feed.slice(Math.max(feedCount, feed.length - FEED_SHOWN));
        feedCount = feed.length;
        const added = fresh.map(item => {
            const row = feedRow(item);
            const top = feedList.firstElementChild;
            if (item.reply_to && top) {
                let after = top;                    // the newest post, and any answers already under it
                while (after.nextElementSibling && after.nextElementSibling.classList.contains('is-reply')) {
                    after = after.nextElementSibling;
                }
                after.after(row);
            } else {
                feedList.prepend(row);
            }
            return row;
        });
        while (feedList.children.length > FEED_SHOWN) {
            feedList.lastElementChild.remove();
        }
        added.forEach(fitNames);
        tickAgo(feedList, raceClock());
    }

    function showSide(name) {
        const feed = name === 'feed' && Boolean(feedCard);
        localStorage.setItem('leftTab', feed ? 'feed' : 'wall');
        sideTabs.forEach(tab => tab.setAttribute('aria-selected', String((tab.dataset.side === 'feed') === feed)));
        if (feedCard) {
            feedCard.hidden = !feed;
            leftStack.classList.toggle('shows-feed', feed);
            feedCount = -1;                         // drawn afresh now that it can be measured
            if (raceData) {
                renderBroadcast(raceData.feed || []);
                markNew(raceData);
            }
        }
    }
    sideTabs.forEach(tab => tab.addEventListener('click', () => showSide(tab.dataset.side)));

    // ---- Readouts: what a stop costs right now, the wind, and how much grip the track has ----
    const COMPASS = ['north', 'north-east', 'east', 'south-east', 'south', 'south-west', 'west', 'north-west'];
    function renderReadouts(data) {
        if (!document.getElementById('readouts')) {
            return;       // a page from before the readouts existed, still open on a running server
        }
        const weather = (data.track && data.track.weather) || {};
        const cheap = data.flag === 'sc';
        document.getElementById('pit-loss').textContent = data.pit_loss ?? '--';
        const pit = document.getElementById('readout-pit');
        pit.dataset.tone = cheap ? 'good' : '';
        pit.title = cheap ? 'A stop costs less while the safety car is out' : 'The time a pit stop costs';
        // the cautions so far (a safety car, a virtual one, a stage break), yellow while one is out;
        // the cars out of the race, red once there are any
        const cautions = document.getElementById('cautions');
        if (cautions) {
            cautions.textContent = (data.events || []).filter(event => event.code === 'sc_out').length;
            document.getElementById('readout-cautions').dataset.tone = data.flag === 'sc' || data.neutral ? 'warn' : '';
            const out = (data.cars || []).filter(car => car.out).length;
            document.getElementById('retired').textContent = out;
            document.getElementById('readout-out').dataset.tone = out ? 'bad' : '';
        }

        // wind and grip are the weather's: on the weather widget, under the conditions
        const from = weather.wind_from ?? 0;
        const wind = document.getElementById('wind-text');
        wind.textContent = weather.wind === undefined ? '--' : `Wind ${speedText(weather.wind)}`;
        wind.title = weather.wind === undefined ? '' : `From the ${COMPASS[Math.round(from / 45) % 8]}`;
        const grip = document.getElementById('grip-text');
        grip.textContent = weather.grip === undefined ? '--' : `Grip ${weather.grip}%`;
        grip.className = weather.grip === undefined || weather.grip >= 90 ? '' : weather.grip >= 60 ? 'is-warn' : 'is-bad';
        grip.title = weather.surface ? `Track ${weather.surface.toLowerCase()}` : '';
    }

    // ---- Battle: the car ahead of and behind each player's car, and where each gap is going ----
    const battleCard = document.getElementById('battle-card');
    const battleList = document.getElementById('battle');
    const lapCount = count => `${count} lap${count === 1 ? '' : 's'}`;
    const BATTLE_NOTES = {
        catching: fight => `Catching · ${lapCount(fight.laps)}`,
        dropping: () => 'Dropping back',
        threat: fight => `Closing on you · ${lapCount(fight.laps)}`,
        clear: () => 'Pulling away',
        holding: () => 'Holding',
        caution: () => 'Safety car'
    };
    let battleShown = '';

    // The battle knows its cars by surname; a click opens the driver's card, which goes by the whole
    // name, so each name is linked to its car (the player's by their slot, a rival's by its number)
    function battleRow(side, fight, cars = []) {
        const row = el('div', 'battle-row');
        row.append(icon(side === 'ahead' ? 'chevron.up' : 'chevron.down', 'battle-chevron'));
        if (!fight) {
            row.classList.add('is-empty');
            row.append(el('span', 'battle-rival', side === 'ahead' ? 'Clear road' : 'Nobody behind'), el('span', 'battle-gap', ''),
                el('span', 'battle-note', side === 'ahead' ? 'Leading' : 'Last on the road'));
            return row;
        }
        row.dataset.state = fight.state;
        row.title = `${side === 'ahead' ? 'Ahead' : 'Behind'}: car ${fight.number}`;
        const rival = linkDriver(scrollingName('battle-rival', fight.name), cars.find(car => car.number === fight.number) || { name: fight.name });
        row.append(rival, el('span', 'battle-gap', `${fight.gap < 100 ? fight.gap.toFixed(1) : Math.round(fight.gap)}s`),
            el('span', 'battle-note', BATTLE_NOTES[fight.state](fight)));
        return row;
    }

    function renderBattle(battles, cars = []) {
        const key = JSON.stringify(battles);
        if (key === battleShown) {
            return;
        }
        battleShown = key;
        battleList.replaceChildren(...battles.map(car => {
            const block = el('div', `battle-car player-${car.slot}`);
            const head = el('p', 'battle-head');
            head.append(el('span', 'battle-place', `P${car.position}`),
                linkDriver(scrollingName('battle-name', car.name), cars.find(full => full.ai_or_player === car.slot) || { name: car.name, ai_or_player: car.slot }));
            block.append(head, battleRow('ahead', car.ahead, cars), battleRow('behind', car.behind, cars));
            return block;
        }));
        fitNames(battleList);
    }

    // The card turns from the battle to the RS24 panel with the ⓘ in its corner, and back with
    // the ✕ there (a click on a name in the battle opens that driver, so the card itself doesn't flip)
    const battleFlip = document.getElementById('battle-flip');
    if (battleFlip) {
        battleFlip.addEventListener('click', () => {
            const menu = battleCard.dataset.page === 'battle';
            battleCard.dataset.page = menu ? 'menu' : 'battle';
            battleFlip.setAttribute('aria-label', menu ? 'Back to Battle' : 'RS24');
            battleFlip.title = menu ? 'Back to Battle' : 'RS24';
        });
    }

    function renderStatus(data) {
        const track = data.track;
        if (!track || !data.cars.length) {
            return;
        }
        const weather = track.weather;
        const lapsRun = Math.max(0, data.lap - 1);
        const leaderTime = data.cars[0].total_race_time;
        const lapsToGo = Math.max(0, data.lap_count - lapsRun);
        const averageLap = lapsRun > 0 ? leaderTime / lapsRun : data.lap_time || DEFAULT_LAP_TIME;
        const finish = track.start_time + (leaderTime + lapsToGo * averageLap) / 60;
        const minutes = Math.round(finish) % (24 * 60);
        const hour = ((track.start_time + leaderTime / 60) / 60) % 24;
        const sun = daylight(hour) * (1 - (lookOf(weather.condition).clouds || 0) * 0.7);
        document.getElementById('status-togo').textContent = lapsToGo;
        document.getElementById('status-finish').textContent = `~${String(Math.floor(minutes / 60)).padStart(2, '0')}:${String(minutes % 60).padStart(2, '0')}`;
        fitStatus();
    }

    // Shows every status item that fits beside race control, dropping the least important first
    const statusBar = document.querySelector('.status-bar');
    const statusItems = [...document.querySelectorAll('.status-item')];
    function fitStatus() {
        statusItems.forEach(item => { item.hidden = false; });
        for (let i = statusItems.length - 1; i > 0 && statusBar.scrollWidth > statusBar.clientWidth + 1; i--) {
            statusItems[i].hidden = true;
        }
    }
    window.addEventListener('resize', () => requestAnimationFrame(fitStatus));

    // ---- Track and weather widget ----

    let shownTrackId = null;

    function renderTrack(track) {
        // a race with a title is shown by it, like an event's ticket: the title, then where it is
        const event = track.event;
        const shown = `${track.id}|${event ? event.title : ''}`;
        if (shown === shownTrackId) {
            return;
        }
        shownTrackId = shown;

        setMarquee(document.getElementById('track-name'), event ? event.title : track.name);
        setMarquee(document.getElementById('track-location'), event ? `${track.short} · ${track.location}` : track.location);
        // The photo shows once it has loaded and the first grading is on
        const photo = document.getElementById('scene-photo');
        photo.classList.remove('is-ready');
        photo.onload = () => requestAnimationFrame(() => photo.classList.add('is-ready'));
        photo.src = `/static/${track.photo}`;
        settle(sceneCard);
        backdrop.setTrack(track);
        shownPhase = null;

        setUpMap(track);
    }

    // ---- Weather radar ----
    // The weather widget's second page, like the radar in Apple Weather: the track in the
    // middle of a dark map, rain (or snow, or sand) drifting toward it before the weather
    // turns and away after it clears, and below, the forecast lap by lap like the hourly
    // strip. Click the widget (or its dots) to flip pages; it turns to the radar by itself
    // when a change is near, and back once it has come.

    const radarCard = document.getElementById('weather-widget');
    const radarCanvas = document.getElementById('radar-canvas');
    const radarContext = radarCanvas.getContext('2d');
    const radarHeadline = document.getElementById('radar-headline');
    const radarTitle = document.getElementById('radar-title');
    const RADAR_LAYERS = {   // each map's title, with its symbol
        precipitation: ['cloud.rain', 'Precipitation'], wind: ['wind', 'Wind'], visibility: ['eye', 'Visibility']
    };
    const radarStrip = document.getElementById('radar-strip');
    const DRY = new Set(['Sunny', 'Partly Cloudy', 'Cloudy', 'Heatwave']);
    // was: the last condition seen; gone: the wet weather that just moved on, and the lap it did
    // layer: which map is showing (RADAR_LAYERS)
    const radar = { page: 'photo', autoFor: null, running: false, data: null, was: null, gone: null, layer: 'precipitation' };

    function showWidgetPage(page) {
        radar.page = page;
        radarCard.dataset.page = page;
        if (page === 'radar' && !radar.running) {
            radar.running = true;
            requestAnimationFrame(radarFrame);
        }
    }
    radarCard.addEventListener('click', () => {
        radar.autoFor = null;
        showWidgetPage(radar.page === 'photo' ? 'radar' : 'photo');
    });

    // The condition on a given lap, from the forecast
    function conditionAt(data, lap) {
        let condition = data.track.weather.condition;
        (data.forecast || []).forEach(change => {
            if (change.lap < lap) condition = change.condition;
        });
        return condition;
    }

    function renderRadar(data) {
        radar.data = data;
        const lapsRun = data.lap - 1;
        const next = (data.forecast || []).find(change => change.lap >= lapsRun);
        const now = data.track.weather.condition;
        // Wet weather that has just moved on keeps drifting away on the radar for a while
        if (radar.was && radar.was !== now && RADAR_WEATHER[radar.was]) {
            radar.gone = { kind: RADAR_WEATHER[radar.was], lap: lapsRun };
        }
        if (lapsRun === 0 || (radar.gone && lapsRun - radar.gone.lap > 12)) {
            radar.gone = null;
        }
        radar.was = now;
        if (next) {
            const laps = Math.max(1, next.lap - lapsRun);
            radarHeadline.textContent = DRY.has(next.condition) && !DRY.has(now)
                ? `Clearing in ~${laps} lap${laps > 1 ? 's' : ''}` : `${next.condition} in ~${laps} lap${laps > 1 ? 's' : ''}`;
        } else {
            radarHeadline.textContent = DRY.has(now) ? 'No change expected' : `${now} to the flag`;
        }

        // Which map it is, like the map layers in Apple Weather: dust shows on the wind map,
        // fog on its own, everything else on precipitation
        const scales = [RADAR_WEATHER[now], radar.gone && radar.gone.kind, next && RADAR_WEATHER[next.condition]]
            .filter(Boolean).map(kind => kind[0]);
        const layer = scales.includes('sand') ? 'wind'
            : scales.length && scales.every(scale => scale === 'fog') ? 'visibility' : 'precipitation';
        if (radar.layer !== layer) {
            radar.layer = layer;
            radarTitle.replaceChildren(icon(RADAR_LAYERS[layer][0]), RADAR_LAYERS[layer][1]);
        }
        // The forecast strip: now, then every 10 laps
        const cells = [0, 10, 20, 30, 40].filter(ahead => lapsRun + ahead <= data.lap_count).map(ahead => {
            const lap = lapsRun + ahead;
            const cell = el('li', 'radar-cell');
            cell.append(el('span', 'radar-when', ahead === 0 ? 'Now' : `L${lap}`), icon(weatherSymbol(conditionAt(data, lap + 1))));
            return cell;
        });
        radarStrip.replaceChildren(...cells);

        // Turn to the radar by itself when a change is near, and back a few laps after it
        if (next && next.lap - lapsRun <= 12 && radar.autoFor !== next.lap && radar.page === 'photo') {
            radar.autoFor = next.lap;
            showWidgetPage('radar');
        } else if (radar.autoFor !== null && lapsRun - radar.autoFor >= 4 && radar.page === 'radar') {
            radar.autoFor = null;
            showWidgetPage('photo');
        }
    }

    // The map under the radar: the satellite Earth from the globe, cropped to the land around
    // the track and darkened, like the map in Apple Weather
    const earthImage = new Image();
    earthImage.src = '/static/images/earth.jpg';
    let radarMap = null;
    let radarMapKey = '';

    function radarBase(track, w, h) {
        const key = `${track.id}|${w}|${h}`;
        if (radarMapKey === key && radarMap) {
            return radarMap;
        }
        if (!earthImage.complete || !earthImage.naturalWidth || !track.coords) {
            return null;
        }
        radarMapKey = key;
        radarMap = document.createElement('canvas');
        radarMap.width = w * 2;
        radarMap.height = h * 2;
        const ctx = radarMap.getContext('2d');
        const [lat, lon] = track.coords;
        const spanLon = 16;                                        // degrees across
        const spanLat = spanLon * (h / w) / Math.max(0.35, Math.cos(lat * Math.PI / 180));
        const iw = earthImage.naturalWidth;
        const ih = earthImage.naturalHeight;
        // The track sits a little right of middle, where the weather drifts in from the west
        const left = ((lon - spanLon * 0.6 + 180) / 360) * iw;
        const top = ((90 - (lat + spanLat * 0.55)) / 180) * ih;
        ctx.imageSmoothingQuality = 'high';
        ctx.drawImage(earthImage, left, top, (spanLon / 360) * iw, (spanLat / 180) * ih, 0, 0, radarMap.width, radarMap.height);
        // Darker and cooler, so the weather stands out
        ctx.fillStyle = 'rgba(6, 14, 28, 0.58)';
        ctx.fillRect(0, 0, radarMap.width, radarMap.height);
        ctx.globalCompositeOperation = 'saturation';
        ctx.fillStyle = 'rgba(0, 0, 0, 0.45)';
        ctx.fillRect(0, 0, radarMap.width, radarMap.height);
        ctx.globalCompositeOperation = 'source-over';
        return radarMap;
    }

    // Radar colors for each kind of weather, from light to heavy, and how heavy it gets
    const RAIN_SCALE = [[0.26, [52, 199, 89, 0]], [0.38, [52, 199, 89, 0.62]], [0.58, [255, 214, 10, 0.75]], [0.74, [255, 159, 10, 0.82]], [0.88, [255, 69, 58, 0.88]], [1, [191, 90, 242, 0.95]]];
    const RADAR_SCALES = {
        rain: RAIN_SCALE,
        snow: [[0.18, [160, 210, 255, 0]], [0.35, [160, 210, 255, 0.7]], [0.65, [220, 238, 255, 0.85]], [1, [255, 255, 255, 1]]],
        // dust: pale sand where it's thin, through amber to rust where it's thick (no pure yellow,
        // which turns olive over the dark map)
        sand: [[0.16, [242, 196, 140, 0]], [0.3, [242, 196, 140, 0.3]], [0.52, [250, 160, 80, 0.5]], [0.76, [232, 112, 52, 0.66]], [1, [196, 76, 40, 0.78]]],
        fog: [[0.15, [200, 205, 215, 0]], [0.4, [200, 205, 215, 0.45]], [1, [230, 233, 240, 0.7]]]
    };
    const RADAR_WEATHER = {   // which scale, and how heavy at its heaviest (0..1)
        'Rain': ['rain', 0.55], 'Downpour': ['rain', 0.78], 'Thunderstorm': ['rain', 0.92], 'Hail': ['rain', 1],
        'Typhoon': ['rain', 0.97], 'Snow': ['snow', 0.7], 'Blizzard': ['snow', 1], 'Sandstorm': ['sand', 0.9], 'Fog': ['fog', 0.8]
    };

    // Smooth value noise, a few octaves of it, for patchy weather
    const hash = (x, y) => {
        const n = Math.sin(x * 127.1 + y * 311.7) * 43758.5453;
        return n - Math.floor(n);
    };
    function noise(x, y) {
        const xi = Math.floor(x), yi = Math.floor(y);
        const xf = x - xi, yf = y - yi;
        const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
        const a = hash(xi, yi), b = hash(xi + 1, yi), c = hash(xi, yi + 1), d = hash(xi + 1, yi + 1);
        return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
    }
    // Each finer octave is turned a little, so the cells don't line up on the noise's square grid
    const fbm = (x, y) => noise(x, y) * 0.55
        + noise(x * 1.7 - y * 1.1 + 5.2, x * 1.1 + y * 1.7 + 1.3) * 0.3
        + noise(x * 3.1 + y * 2.9 + 9.7, y * 3.1 - x * 2.9 + 4.1) * 0.15;

    function colorFor(scale, value) {
        if (value <= scale[0][0]) return null;
        for (let i = 1; i < scale.length; i++) {
            const [stop, color] = scale[i];
            if (value <= stop) {
                const [prevStop, prev] = scale[i - 1];
                const t = (value - prevStop) / (stop - prevStop);
                return prev.map((channel, k) => channel + (color[k] - channel) * t);
            }
        }
        return scale[scale.length - 1][1];
    }

    // The weather painted small, then stretched, which makes it soft like a radar image.
    // Each band is a field of patchy noise, heaviest in its middle; one sits over the track
    // when the weather there is wet, and one drifts in from the west (or away to the east)
    // as a change gets close.
    const field = document.createElement('canvas');
    field.width = 108;
    field.height = 80;
    const fieldContext = field.getContext('2d');
    const fieldImage = fieldContext.createImageData(field.width, field.height);

    function paintField(bands, time) {
        const { width, height } = field;
        const data = fieldImage.data;
        for (let y = 0; y < height; y++) {
            for (let x = 0; x < width; x++) {
                let best = null;
                let bestValue = 0;
                bands.forEach(band => {
                    const nx = x / width, ny = y / height;
                    // Dust blows out in long plumes along the wind; rain and snow come in cells
                    const dusty = band.scale === 'sand';
                    const dx = (nx - band.x) / (band.reach * (dusty ? 1.3 : 1));
                    const dy = (ny - band.y) / (band.reach * (dusty ? 1.1 : 1.6));
                    const shape = Math.max(0, 1 - Math.sqrt(dx * dx + dy * dy));
                    if (shape <= 0) return;
                    // Patchy at the edges, filling in toward the middle like a storm's core
                    const texture = (dusty
                        ? fbm(nx * 2.2 + band.seed - time * 0.22, ny * 10 + band.seed * 0.7)
                        : fbm(nx * 6 + band.seed - time * 0.05, ny * 6 + band.seed * 0.7)) * 0.7 + shape * 0.3;
                    const value = Math.min(1, shape * texture * 1.6) * band.heavy;
                    if (value > bestValue) {
                        bestValue = value;
                        best = band;
                    }
                });
                const color = best ? colorFor(RADAR_SCALES[best.scale], bestValue) : null;
                const i = (y * width + x) * 4;
                if (color) {
                    data[i] = color[0]; data[i + 1] = color[1]; data[i + 2] = color[2]; data[i + 3] = color[3] * 255 * best.strength;
                } else {
                    data[i + 3] = 0;
                }
            }
        }
        fieldContext.putImageData(fieldImage, 0, 0);
    }

    // The wind map's streaks, like Apple Weather's: specks blown across the map, each leaving
    // a fading trail. They follow a gently curling flow from the west, quicker in stronger
    // wind and much quicker inside the dust, where they turn the color of sand.
    const windTrails = document.createElement('canvas');
    const windContext = windTrails.getContext('2d');
    const WIND_SPECKS = 150;
    // A speck starts anywhere on the map, part way through its life so they don't all start together
    const spawnSpeck = (speck = {}) => Object.assign(speck, {
        x: Math.random() * 1.1 - 0.1, y: Math.random(), life: 30 + Math.random() * 50, age: 0
    });
    const windSpecks = Array.from({ length: WIND_SPECKS }, () => {
        const speck = spawnSpeck();
        speck.age = Math.floor(Math.random() * speck.life);
        return speck;
    });

    function dustAt(x, y) {
        const fx = Math.min(field.width - 1, Math.max(0, Math.floor(x * field.width)));
        const fy = Math.min(field.height - 1, Math.max(0, Math.floor(y * field.height)));
        return fieldImage.data[(fy * field.width + fx) * 4 + 3] / 255;
    }

    function drawWind(ctx, w, h, time, mph) {
        if (windTrails.width !== radarCanvas.width || windTrails.height !== radarCanvas.height) {
            windTrails.width = radarCanvas.width;
            windTrails.height = radarCanvas.height;
        }
        const sx = windTrails.width, sy = windTrails.height;
        // The old trails fade a little every frame
        windContext.globalCompositeOperation = 'destination-out';
        windContext.fillStyle = 'rgba(0, 0, 0, 0.1)';
        windContext.fillRect(0, 0, sx, sy);
        windContext.globalCompositeOperation = 'source-over';
        windContext.lineCap = 'round';
        windContext.lineWidth = 1.3 * (sx / w);
        const strength = Math.min(1.5, Math.max(0.6, mph / 30));
        windSpecks.forEach(speck => {
            if (speck.age > speck.life || speck.x > 1.02 || speck.y < -0.05 || speck.y > 1.05) {
                spawnSpeck(speck);
            }
            const dust = dustAt(speck.x, speck.y);
            const angle = (fbm(speck.x * 2.5 + 11, speck.y * 2.5 + time * 0.05) - 0.5) * 1.4;
            const speed = (0.006 + 0.016 * dust) * strength;
            const x0 = speck.x, y0 = speck.y;
            speck.x += Math.cos(angle) * speed;
            speck.y += Math.sin(angle) * speed * (w / h);
            speck.age++;
            const fade = Math.min(1, speck.age / 6, (speck.life - speck.age) / 8);
            windContext.strokeStyle = dust > 0.15
                ? `rgba(255, 240, 215, ${(0.55 + 0.45 * dust) * fade})`
                : `rgba(255, 255, 255, ${0.45 * fade})`;
            windContext.beginPath();
            windContext.moveTo(x0 * sx, y0 * sy);
            windContext.lineTo(speck.x * sx, speck.y * sy);
            windContext.stroke();
        });
        ctx.drawImage(windTrails, 0, 0, w, h);
    }

    let lastRadarDraw = 0;
    function radarFrame(now) {
        if (radar.page !== 'radar' || !radar.data) {
            radar.running = false;
            return;
        }
        requestAnimationFrame(radarFrame);
        if (now - lastRadarDraw < 50) {
            return;                                                // about 20 frames a second is plenty
        }
        lastRadarDraw = now;
        const data = radar.data;
        const track = data.track;
        const ratio = Math.min(window.devicePixelRatio || 1, 2);
        const w = radarCanvas.clientWidth;
        const h = radarCanvas.clientHeight;
        if (radarCanvas.width !== Math.round(w * ratio)) {
            radarCanvas.width = Math.round(w * ratio);
            radarCanvas.height = Math.round(h * ratio);
        }
        const ctx = radarContext;
        const time = now / 1000;
        ctx.setTransform(ratio, 0, 0, ratio, 0, 0);

        // The map
        const base = radarBase(track, w, h);
        if (base) {
            ctx.drawImage(base, 0, 0, w, h);
        } else {
            ctx.fillStyle = '#0d1a2a';
            ctx.fillRect(0, 0, w, h);
        }

        // The weather: over the track now, and what's coming in or going away
        const pin = { x: 0.6, y: 0.55 };
        const lapsRun = data.lap - 1;
        const next = (data.forecast || []).find(change => change.lap >= lapsRun);
        const bands = [];
        const nowKind = RADAR_WEATHER[track.weather.condition];
        if (nowKind) {
            // Clearing: it slides east, slowly at first, its back edge crossing the track as it clears
            const leaving = next && !RADAR_WEATHER[next.condition];
            const away = leaving ? Math.max(0, 1 - (next.lap - lapsRun) / 25) : 0;
            bands.push({ scale: nowKind[0], heavy: nowKind[1], x: pin.x + 0.02 + away ** 3 * 0.65 + Math.sin(time * 0.15) * 0.02, y: pin.y,
                         reach: 0.75, seed: 3.1, strength: 1 });
        }
        if (radar.gone && radar.gone.kind !== nowKind) {
            // And once it has, it carries on east and fades
            const since = lapsRun - radar.gone.lap;
            bands.push({ scale: radar.gone.kind[0], heavy: radar.gone.kind[1], x: pin.x + 0.67 + since * 0.04, y: pin.y,
                         reach: 0.75, seed: 3.1, strength: Math.max(0, 1 - since / 12) });
        }
        if (next && RADAR_WEATHER[next.condition] && next.condition !== track.weather.condition) {
            const kind = RADAR_WEATHER[next.condition];
            const coming = Math.max(0, Math.min(1, (next.lap - lapsRun) / 25));
            bands.push({ scale: kind[0], heavy: kind[1], x: pin.x - coming * 1.05, y: pin.y - 0.05,
                         reach: 0.6, seed: 7.7, strength: 1 });
        }
        if (bands.length) {
            paintField(bands, time);
            ctx.imageSmoothingEnabled = true;
            ctx.imageSmoothingQuality = 'high';
            ctx.drawImage(field, 0, 0, w, h);
        }
        if (radar.layer === 'wind') {
            drawWind(ctx, w, h, time, track.weather.wind || 10);
        }

        // Soft shade behind the title at the top and the forecast at the bottom
        const scrim = ctx.createLinearGradient(0, 0, 0, h);
        scrim.addColorStop(0, 'rgba(0, 0, 0, 0.45)');
        scrim.addColorStop(0.32, 'rgba(0, 0, 0, 0)');
        scrim.addColorStop(0.62, 'rgba(0, 0, 0, 0)');
        scrim.addColorStop(1, 'rgba(0, 0, 0, 0.55)');
        ctx.fillStyle = scrim;
        ctx.fillRect(0, 0, w, h);

        // The track's pin: its temperature in a bubble, like Apple Weather (the wind on the wind map)
        const px = w * pin.x;
        const py = h * pin.y;
        const label = radar.layer === 'wind' ? (track.weather.wind === undefined ? '--' : speedText(track.weather.wind)) : airText(track.weather.temperature);
        ctx.font = `600 12px ${mapFont}`;
        const bw = ctx.measureText(label).width + 16;
        const bh = 22;
        ctx.shadowColor = 'rgba(0, 0, 0, 0.45)';
        ctx.shadowBlur = 8;
        ctx.beginPath();
        ctx.roundRect(px - bw / 2, py - bh - 6, bw, bh, bh / 2);
        ctx.fillStyle = 'rgba(28, 28, 32, 0.9)';
        ctx.fill();
        ctx.shadowBlur = 0;
        ctx.lineWidth = 1;
        ctx.strokeStyle = 'rgba(255, 255, 255, 0.55)';
        ctx.stroke();
        ctx.fillStyle = '#fff';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(label, px, py - bh / 2 - 5.5);
        ctx.beginPath();
        ctx.arc(px, py, 3.5, 0, Math.PI * 2);
        ctx.fillStyle = '#fff';
        ctx.fill();
        ctx.lineWidth = 1.5;
        ctx.strokeStyle = 'rgba(0, 0, 0, 0.5)';
        ctx.stroke();
    }

    // ---- Track scene and race clock ----
    // The race has a local start time; the clock at the track moves on with the
    // leader's time on track, so a late start runs through sunset into the night.
    // The track photo is graded to match: daylight, sunset, night with floodlights, rain.

    const sceneCard = document.getElementById('weather-widget');
    const sceneWeather = createWeatherFX(document.getElementById('scene-rain'), { glass: true });
    let shownPhase = null;
    // The rare things the sky and the ground do (the race's "sky"): the clock's name and symbol for each
    const SIGHTS = { eclipse: ['Solar eclipse', 'moon'], bloodmoon: ['Blood moon', 'moon'], meteors: ['Meteor shower', 'sparkles'],
                     aurora: ['Aurora', 'sparkles'], rainbow: ['Rainbow', 'sun.max'], earthquake: ['Earthquake', 'exclamationmark.triangle'],
                     surge: ['Extreme weather', 'exclamationmark.triangle'] };
    let shaken = null;               // the earthquake the page has already shaken for
    // An earthquake: everything on the page shakes for a few seconds (not for someone who asked for less motion)
    function shake() {
        document.documentElement.classList.add('quake');
        setTimeout(() => document.documentElement.classList.remove('quake'), 4200);
    }

    // The sun's path across the clock: midnight at the edges, noon at the top,
    // crossing the horizon at six in the morning and six in the evening
    const sunPathPoint = hour => [hour / 24 * 240, 24 + 18 * Math.cos(hour / 24 * Math.PI * 2)];
    const sunPath = Array.from({ length: 49 }, (_, i) => sunPathPoint(i / 2))
        .map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`).join(' ');
    document.getElementById('sun-curve').setAttribute('d', sunPath);
    document.getElementById('sun-curve-day').setAttribute('d', sunPath);

    function renderScene(data) {
        const track = data.track;
        const weather = track.weather;
        const leaderTime = data.cars.length ? data.cars[0].total_race_time : 0;
        const minutes = track.start_time + leaderTime / 60;
        const hour = (minutes / 60) % 24;
        // what the sky or the ground is doing (an eclipse takes the daylight away for a while)
        const sights = data.sky || [];
        const sight = kind => (sights.find(item => item.kind === kind) || {}).amount || 0;
        const light = daylight(hour) * (1 - 0.9 * sight('eclipse'));
        const weatherLook = lookOf(weather.condition);
        const grey = weatherLook.grey || 0;
        const quake = sights.find(item => item.kind === 'earthquake');
        if (quake && shaken !== `${data.race_serial}|${quake.from}`) {
            shaken = `${data.race_serial}|${quake.from}`;
            shake();
        }

        // Grade the photo: darker and bluer toward night with floodlights, warm at sunset,
        // washed out under cloud and rain, orange in a sandstorm, burning in a heatwave
        const phaseNow = phaseOf(hour);
        const { top } = skyFor(hour, weather.condition);
        const warm = phaseNow === 'Sunset' || phaseNow === 'Dawn' ? 0.5 : phaseNow === 'Dusk' ? 0.35 : 0.18;
        const brightness = (0.55 + 0.45 * light) * (1 - (weatherLook.dark || 0) * 0.3);
        const photoFilter = `saturate(${(1 - grey * 0.55).toFixed(2)}) brightness(${brightness.toFixed(2)}) contrast(${(1 + 0.08 * (1 - light)).toFixed(2)})`;
        sceneCard.style.setProperty('--photo-filter', photoFilter);
        const blood = sight('bloodmoon');
        sceneCard.style.setProperty('--tint', blood > 0.3 && !weatherLook.tint ? '#8a1c14' : weatherLook.tint || rgb(top));
        sceneCard.style.setProperty('--tint-opacity', (blood > 0.3 && !weatherLook.tint ? 0.3 * blood : weatherLook.tintOpacity || warm).toFixed(2));
        sceneCard.style.setProperty('--night-opacity', ((1 - light) * 0.55).toFixed(2));
        sceneCard.style.setProperty('--glow-opacity', ((1 - light) * 0.6).toFixed(2));
        sceneCard.classList.toggle('has-weather', Boolean(weatherLook.fx));
        sceneWeather.set(weatherLook.fx || null, weatherLook);
        sceneWeather.boost(1 + sight('surge'));
        backdrop.setScene(hour, weather.condition, sights);
        map.fog = Math.min(0.85, (weatherLook.haze || 0) + 0.3 * sight('surge'));

        // Text that changes with the time of day and the weather: a clear night shows a moon
        // the clock's label is the part of the day, or what the sky is doing instead
        const showing = sights.filter(item => item.amount > 0)[0];
        const phase = phaseOf(hour);
        const sceneKey = `${phase}|${weather.condition}|${weather.temperature}|${showing ? showing.kind : ''}|${units}`;
        if (sceneKey !== shownPhase) {
            shownPhase = sceneKey;
            sceneCard.dataset.weather = weather.condition;
            document.getElementById('weather-temp').textContent = airText(weather.temperature);
            document.getElementById('weather-range').title = `High ${airText(weather.high)}, low ${airText(weather.low)}`;
            const night = light < 0.3;
            const look = WEATHER[weather.condition] || WEATHER['Sunny'];
            const label = night && weather.condition === 'Sunny' ? 'Clear' : weather.condition;
            document.getElementById('weather-icon').replaceChildren(icon(weatherSymbol(weather.condition, night)));
            document.getElementById('weather-condition').textContent = `${label} · Track ${weather.surface.toLowerCase()}`;
            document.getElementById('clock-phase').dataset.phase = phase;
            const sightName = showing && (showing.kind === 'surge' ? showing.name.replace(/^./, letter => letter.toUpperCase()) : SIGHTS[showing.kind][0]);
            document.getElementById('clock-phase-name').textContent = sightName || phase;
            document.getElementById('clock-phase-icon').style.setProperty('--icon',
                `url("/static/icons/${showing ? SIGHTS[showing.kind][1] : { Dawn: 'sunrise', Sunset: 'sunset', Dusk: 'moon', Night: 'moon' }[phase] || 'sun.max'}.svg")`);
            document.getElementById('race-clock').toggleAttribute('data-dark', night);
        }

        // The sun (or moon) on its path through the day
        const [sunX, sunY] = sunPathPoint(hour);
        const sunDot = document.getElementById('sun-dot');
        sunDot.setAttribute('cx', sunX.toFixed(1));
        sunDot.setAttribute('cy', sunY.toFixed(1));

        // Clock: local time with a blinking colon, then the race time
        const local = Math.floor(minutes) % (24 * 60);
        const clockTime = document.getElementById('clock-time');
        const hh = String(Math.floor(local / 60)).padStart(2, '0');
        const mm = String(local % 60).padStart(2, '0');
        if (clockTime.dataset.time !== `${hh}:${mm}`) {
            clockTime.dataset.time = `${hh}:${mm}`;
            clockTime.innerHTML = segmentDisplay(`${hh}:${mm}`);
            clockTime.setAttribute('aria-label', `Track time ${hh}:${mm}`);
        }
        const race = Math.max(0, Math.floor(leaderTime));
        const raceText = `${Math.floor(race / 3600)}:${String(Math.floor(race / 60) % 60).padStart(2, '0')}:${String(race % 60).padStart(2, '0')}`;
        document.getElementById('clock-race').textContent = raceText;
    }

    // ---- Track map (pit wall) ----
    // The track in 3D, drawn on a canvas like a satnav: the ground is a tilted plane with a
    // grid on it, fading out toward the horizon. "Track" shows the whole circuit; #2 and #3
    // ride along behind that player's car, heading up, like GPS. Every car sits on the
    // outline by its time gap to the leader, and the whole field cruises round the lap so
    // the view keeps moving; after each lap the gaps glide to their new size.

    const MAP_SAMPLES = 480;          // points measured along the outline
    const MAP_LAP_SECONDS = 16;       // how long the field takes to cruise one lap on the map on auto play
    const MAP_VIEWS = {               // tilt in degrees; sizes in pixels where the camera looks
        track:  { tilt: 40, road: 3, glow: 14, dash: 2, car: 3.4, player: 6.5, line: 18, lineDepth: 3 },
        follow: { tilt: 56, road: 8, glow: 30, dash: 3, car: 5, player: 8.5, line: 28, lineDepth: 7 }
    };
    const mapCanvas = document.getElementById('track-map');
    const mapContext = mapCanvas.getContext('2d');
    const glowLayer = document.createElement('canvas');   // the glow, drawn solid then laid on faintly
    const glowContext = glowLayer.getContext('2d');
    const mapOutline = document.getElementById('track-outline');
    const mapLegend = document.getElementById('map-legend');
    const mapViewButtons = [...document.querySelectorAll('.map-views .mini-option')];
    document.querySelectorAll('.map-view-name').forEach(label => setMarquee(label, label.textContent.trim()));
    const mapStill = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const rootStyle = getComputedStyle(document.documentElement);
    const mapColors = {
        1: rootStyle.getPropertyValue('--player-1').trim() || '#ff453a',
        2: rootStyle.getPropertyValue('--player-2').trim() || '#0a84ff',
        leader: rootStyle.getPropertyValue('--timing-yellow').trim() || '#ffd60a'
    };
    const mapFont = getComputedStyle(document.body).fontFamily;

    const map = {
        points: [],             // [x, y] at even steps along the outline
        box: null,              // the outline's bounds
        start: 0,               // the start/finish line, as a share of the outline
        travel: 1,              // +1: cars run against the outline's drawing order, -1: with it
        cars: new Map(),        // car number -> { behind, target, slot, leader }
        phase: 0,               // laps the field has driven: the leader is at the line on a whole number
        trip: null,             // a Next Lap being driven: { from, to, start, ms }, the leader brought round to the line
        cruise: false,          // on auto play the field cruises on at its own pace instead
        go: 0,                  // 0 stopped to 1 driving, easing with raceMotion
        grid: 1,                // how far the field is lined up two by two on the grid, 0 to 1
        onGrid: true,           // whether it should be: no lap run yet
        lap: null,              // the race's lap at the last update
        flag: 'green',
        fog: 0,                 // fog or dust, 0 to 1: the far road fades out sooner
        fogShown: 0,            // easing toward it, so fog rolls in
        view: ['track', '1', '2'].includes(localStorage.getItem('mapView')) ? localStorage.getItem('mapView') : '1',
        camera: null,           // the camera last drawn with
        from: null,             // the camera being left when the view changes
        blend: 1,               // 0..1 of the way from it to the new view
        heading: null,          // the follow camera's smoothed heading
        fit: null,              // the camera that frames the whole track
        width: 0, height: 0, ratio: 1, depth: 600
    };

    function setUpMap(track) {
        map.travel = track.direction === 'with' ? -1 : 1;
        mapOutline.setAttribute('d', track.outline);
        const length = mapOutline.getTotalLength();
        map.points = Array.from({ length: MAP_SAMPLES + 1 }, (_, i) => {
            const point = mapOutline.getPointAtLength(length * i / MAP_SAMPLES);
            return [point.x, point.y];
        });
        const xs = map.points.map(point => point[0]);
        const ys = map.points.map(point => point[1]);
        const x = Math.min(...xs), y = Math.min(...ys);
        const w = Math.max(...xs) - x, h = Math.max(...ys) - y;
        map.box = { x, y, w, h, cx: x + w / 2, cy: y + h / 2, size: Math.max(w, h) };

        // The start/finish line: the measured point closest to it
        const [sx, sy] = track.start;
        let best = Infinity;
        map.points.forEach(([px, py], i) => {
            const distance = (px - sx) ** 2 + (py - sy) ** 2;
            if (distance < best) {
                best = distance;
                map.start = i / MAP_SAMPLES;
            }
        });
        map.cars.clear();
        map.phase = 0;
        map.heading = null;
        map.from = null;
        map.blend = 1;
        map.profile = speedProfile(track.series);
        sizeMap();
    }

    // ---- Speed trace ----
    // How fast a car goes round the lap, worked out from the track's shape: every point gets
    // a top speed from how tight the bend is there, then passes round the lap limit how
    // hard a car can speed up and brake, which gives each corner its braking zone. Speeds
    // run between the series' slowest corner and top speed (an F1 hairpin to the end of a
    // straight; ovals never slow down much). The speeds go in race order from the line.

    const SERIES_SPEED = {   // slowest corner and top speed, mph
        'Formula 1': [50, 205], 'Street': [45, 185], 'Road course': [60, 190], 'Oval': [160, 200]
    };
    const PROFILE_POINTS = 360;

    function speedProfile(series) {
        const [slowest, fastest] = SERIES_SPEED[series] || SERIES_SPEED['Formula 1'];
        const points = Array.from({ length: PROFILE_POINTS }, (_, k) => onTrack(k / PROFILE_POINTS));
        const headings = points.map((point, k) => {
            const next = points[(k + 1) % PROFILE_POINTS];
            return Math.atan2(next[1] - point[1], next[0] - point[0]);
        });
        // How sharply the track turns at each point, smoothed over a short stretch
        const bend = headings.map((heading, k) => Math.abs(turn(headings[(k - 1 + PROFILE_POINTS) % PROFILE_POINTS], heading)));
        const smooth = bend.map((_, k) => {
            let sum = 0;
            for (let d = -4; d <= 4; d++) sum += bend[(k + d + PROFILE_POINTS) % PROFILE_POINTS];
            return sum / 9;
        });
        const sharpest = Math.max(...smooth) || 1;
        const reach = fastest / slowest - 1;
        let speed = smooth.map(b => fastest / (1 + reach * b / sharpest));
        // Speeding up takes about 15% of a lap from slowest to fastest; braking about 5%
        const accel = (fastest ** 2 - slowest ** 2) / (2 * 0.15 * PROFILE_POINTS);
        const brake = (fastest ** 2 - slowest ** 2) / (2 * 0.05 * PROFILE_POINTS);
        const corner = speed.slice();
        for (let pass = 0; pass < 2; pass++) {
            for (let k = 0; k < PROFILE_POINTS * 2; k++) {
                const i = k % PROFILE_POINTS;
                const before = speed[(i - 1 + PROFILE_POINTS) % PROFILE_POINTS];
                speed[i] = Math.min(speed[i], Math.sqrt(before ** 2 + 2 * accel));
            }
        }
        const flat = speed.slice();
        for (let pass = 0; pass < 2; pass++) {
            for (let k = PROFILE_POINTS * 2; k > 0; k--) {
                const i = k % PROFILE_POINTS;
                const after = speed[(i + 1) % PROFILE_POINTS];
                speed[i] = Math.min(speed[i], Math.sqrt(after ** 2 + 2 * brake));
            }
        }
        // Where braking pulled the speed down, for the red braking zones
        const braking = speed.map((value, i) => value < flat[i] - 1);
        return { speed, braking, corner, slowest, fastest };
    }

    // Speed at a point of the lap, in mph, slowed by the weather and capped behind the safety car
    function speedAt(laps) {
        const profile = map.profile;
        const share = ((laps % 1) + 1) % 1;
        const t = share * PROFILE_POINTS;
        const i = Math.floor(t) % PROFILE_POINTS;
        const value = profile.speed[i] + (profile.speed[(i + 1) % PROFILE_POINTS] - profile.speed[i]) * (t - Math.floor(t));
        const weather = raceData && raceData.track ? raceData.track.weather : null;
        const slowed = value * (weather ? 30.5 / (30.5 + weather.pace * 3) : 1);
        return map.flag === 'sc' ? Math.min(slowed, 110) : slowed;
    }

    // The strip along the bottom of the map while following a car: the lap's speed, braking
    // zones in red, where the car is now, and its speed in big numbers like a GPS
    function drawSpeedTrace(context, laps, color, opacity) {
        const profile = map.profile;
        if (!profile) {
            return;
        }
        const height = Math.max(22, Math.min(40, map.height * 0.2));
        const top = map.height - height - 4;
        const left = 96;
        const right = map.width - 14;
        // The readout shows only while the car is moving: on the grid, paused or after the flag it's hidden
        const now = speedAt(laps) * (map.flag === 'checkered' ? 0 : map.go);
        context.save();
        context.globalAlpha = opacity;

        // The panel
        context.beginPath();
        context.roundRect(8, top - 2, map.width - 16, height + 4, 10);
        context.fillStyle = 'rgba(10, 12, 22, 0.55)';
        context.fill();

        // The big readout, in the series' unit
        if (now >= 1) {
            context.fillStyle = '#fff';
            context.font = `600 ${Math.round(height * 0.62)}px ${mapFont}`;
            context.textAlign = 'right';
            context.textBaseline = 'alphabetic';
            context.fillText(speedValue(now), left - 30, top + height * 0.78);
            context.font = `400 11px ${mapFont}`;
            context.fillStyle = 'rgba(235, 235, 245, 0.7)';
            context.textAlign = 'left';
            context.fillText(speedUnit(), left - 26, top + height * 0.78);
        }

        // Speed through the lap: white where it's flat out or speeding up, red under braking
        const xOf = k => left + (k / PROFILE_POINTS) * (right - left);
        const yOf = mph => top + height - 3 - ((mph - profile.slowest * 0.8) / (profile.fastest - profile.slowest * 0.8)) * (height - 6);
        context.lineWidth = 1.6;
        context.lineJoin = 'round';
        for (const braking of [false, true]) {
            context.beginPath();
            let drawing = false;
            for (let k = 0; k <= PROFILE_POINTS; k++) {
                const i = k % PROFILE_POINTS;
                if (profile.braking[i] === braking) {
                    const [x, y] = [xOf(k), yOf(profile.speed[i])];
                    if (drawing) context.lineTo(x, y); else context.moveTo(x, y);
                    drawing = true;
                } else {
                    drawing = false;
                }
            }
            context.strokeStyle = braking ? 'rgba(255, 69, 58, 0.95)' : 'rgba(255, 255, 255, 0.75)';
            context.stroke();
        }

        // Where the car is on it
        const share = ((laps % 1) + 1) % 1;
        const x = xOf(share * PROFILE_POINTS);
        context.strokeStyle = 'rgba(255, 255, 255, 0.35)';
        context.lineWidth = 1;
        context.beginPath();
        context.moveTo(x, top + 2);
        context.lineTo(x, top + height - 2);
        context.stroke();
        context.beginPath();
        context.arc(x, yOf(profile.speed[Math.floor(share * PROFILE_POINTS) % PROFILE_POINTS]), 3.5, 0, Math.PI * 2);
        context.fillStyle = color;
        context.fill();
        context.lineWidth = 1.5;
        context.strokeStyle = '#fff';
        context.stroke();
        context.restore();
    }

    // A point on the outline, by share of the way along it
    function pointAt(share) {
        const t = (((share % 1) + 1) % 1) * MAP_SAMPLES;
        const i = Math.min(Math.floor(t), MAP_SAMPLES - 1);
        const a = map.points[i];
        const b = map.points[i + 1];
        return [a[0] + (b[0] - a[0]) * (t - i), a[1] + (b[1] - a[1]) * (t - i)];
    }

    // Where a car is when it's this many laps past the start/finish line
    const onTrack = laps => pointAt(map.start - map.travel * laps);

    // The way the cars are heading there, as an angle on the map
    function headingAt(laps, ahead = 0.004) {
        const [x0, y0] = onTrack(laps);
        const [x1, y1] = onTrack(laps + ahead);
        return Math.atan2(y1 - y0, x1 - x0);
    }

    // The way the road runs over the next stretch, averaged, so the view turns smoothly into corners
    function roadAhead(laps) {
        let x = 0, y = 0;
        for (let step = 0; step < 8; step++) {
            const angle = headingAt(laps + step * 0.0025);
            const weight = 1 - step / 10;
            x += Math.cos(angle) * weight;
            y += Math.sin(angle) * weight;
        }
        return Math.atan2(y, x);
    }

    // The shortest turn from one angle to another
    const turn = (from, to) => Math.atan2(Math.sin(to - from), Math.cos(to - from));

    function sizeMap() {
        const width = mapCanvas.clientWidth;
        const height = mapCanvas.clientHeight;
        if (!width || !height) {
            return;
        }
        const ratio = window.devicePixelRatio || 1;
        if (width !== map.width || height !== map.height || ratio !== map.ratio) {
            Object.assign(map, { width, height, ratio });
            mapCanvas.width = glowLayer.width = Math.round(width * ratio);
            mapCanvas.height = glowLayer.height = Math.round(height * ratio);
        }
        map.depth = Math.max(width * 0.85, height * 2.2);
        if (map.points.length) {
            map.fit = fitTrack();
        }
    }

    new ResizeObserver(sizeMap).observe(mapCanvas);

    // Turns a point on the map into canvas pixels for a camera: the camera looks at (cx, cy),
    // turns the map by angle, scales it to pixels, tilts it back, and puts the looked-at point
    // at (ax, ay). Also gives the depth, and how much things shrink there (1 at the looked-at point).
    function projector(camera) {
        const cos = Math.cos(camera.angle);
        const sin = Math.sin(camera.angle);
        const lean = Math.sin(camera.tilt);
        const rise = Math.cos(camera.tilt);
        const depth = map.depth;
        return (x, y) => {
            const dx = (x - camera.cx) * camera.scale;
            const dy = (y - camera.cy) * camera.scale;
            const across = dx * cos - dy * sin;
            const ahead = -(dx * sin + dy * cos);
            const z = depth + ahead * lean;
            const shrink = depth / z;
            return [camera.ax + across * shrink, camera.ay - ahead * rise * shrink, z, shrink];
        };
    }

    // The camera that frames the whole track, tilted back, centred in the canvas
    function fitTrack() {
        const camera = { cx: map.box.cx, cy: map.box.cy, angle: 0, tilt: MAP_VIEWS.track.tilt * Math.PI / 180,
                         scale: Math.min(map.width / map.box.w, map.height / map.box.h), ax: 0, ay: 0, follow: 0 };
        const bounds = () => {
            const project = projector(camera);
            const box = [Infinity, Infinity, -Infinity, -Infinity];
            map.points.forEach(([x, y]) => {
                const [px, py] = project(x, y);
                box[0] = Math.min(box[0], px);
                box[1] = Math.min(box[1], py);
                box[2] = Math.max(box[2], px);
                box[3] = Math.max(box[3], py);
            });
            return box;
        };
        for (let i = 0; i < 6; i++) {
            const [left, top, right, bottom] = bounds();
            camera.scale *= Math.min(map.width * 0.82 / (right - left), map.height * 0.8 / (bottom - top));
        }
        const [left, top, right, bottom] = bounds();
        camera.ax = map.width / 2 - (left + right) / 2;
        camera.ay = map.height * 0.53 - (top + bottom) / 2;
        return camera;
    }

    // The whole track, swaying a little from side to side
    function trackCamera(time) {
        const sway = mapStill ? 0 : Math.sin(time * Math.PI * 2 / 30) * 0.1;
        return { ...map.fit, angle: sway };
    }

    // Riding behind a player's car, looking a little up the road so the view turns into corners
    function followCamera(slot, dt) {
        const car = [...map.cars.values()].find(c => c.slot === slot);
        if (!car) {
            return null;
        }
        const laps = map.phase - car.behind;
        const [cx, cy] = onTrack(laps);
        const target = -Math.PI / 2 - roadAhead(laps);
        map.heading = map.heading === null ? target : map.heading + turn(map.heading, target) * (1 - Math.exp(-dt / 0.35));
        return { cx, cy, angle: map.heading, tilt: MAP_VIEWS.follow.tilt * Math.PI / 180,
                 scale: map.width / (map.box.size * 0.62), ax: map.width / 2, ay: map.height * 0.6, follow: 1 };
    }

    function mixCameras(a, b, t) {
        const lerp = (from, to) => from + (to - from) * t;
        return {
            cx: lerp(a.cx, b.cx), cy: lerp(a.cy, b.cy), angle: a.angle + turn(a.angle, b.angle) * t,
            tilt: lerp(a.tilt, b.tilt), scale: Math.exp(lerp(Math.log(a.scale), Math.log(b.scale))),
            ax: lerp(a.ax, b.ax), ay: lerp(a.ay, b.ay), follow: lerp(a.follow, b.follow)
        };
    }

    // The view's camera, flying smoothly from the last one when the view changes
    function currentCamera(time, dt) {
        const target = (map.view !== 'track' && followCamera(Number(map.view), dt)) || trackCamera(time);
        if (!map.from || map.blend >= 1) {
            return target;
        }
        map.blend = Math.min(1, map.blend + dt / 1.1);
        const t = map.blend * map.blend * (3 - 2 * map.blend);
        return mixCameras(map.from, target, t);
    }

    function setMapView(view) {
        if (map.camera && !mapStill) {
            map.from = map.camera;
            map.blend = 0;
        }
        map.view = view;
        map.heading = null;
        localStorage.setItem('mapView', view);
        mapViewButtons.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.view === view)));
    }

    mapViewButtons.forEach(button => button.addEventListener('click', () => setMapView(button.dataset.view)));
    mapViewButtons.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.view === map.view)));

    // A straight line on the ground, cut where it would pass behind the camera
    function groundLine(context, project, near, x0, y0, x1, y1) {
        let a = project(x0, y0);
        let b = project(x1, y1);
        if (a[2] < near && b[2] < near) {
            return;
        }
        if (a[2] < near || b[2] < near) {
            const t = (near - a[2]) / (b[2] - a[2]);
            const cut = project(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t);
            if (a[2] < near) a = cut; else b = cut;
        }
        context.moveTo(a[0], a[1]);
        context.lineTo(b[0], b[1]);
    }

    // Strokes the outline so it narrows into the distance: segments are grouped by how far
    // away they are, and each group gets its own width. With every > 1 it draws dashes.
    function strokeOutline(context, projected, near, width, color, every = 1) {
        const groups = new Map();
        for (let i = 0; i < MAP_SAMPLES; i += every) {
            const a = projected[i];
            const b = projected[i + 1];
            if (a[2] < near || b[2] < near) {
                continue;   // only ever far below the canvas
            }
            const group = Math.round(Math.log((a[3] + b[3]) / 2) / Math.log(1.15));
            if (!groups.has(group)) {
                groups.set(group, []);
            }
            groups.get(group).push(a, b);
        }
        context.strokeStyle = color;
        context.lineCap = 'round';
        context.lineJoin = 'round';
        groups.forEach((segments, group) => {
            context.lineWidth = Math.max(0.6, width * 1.15 ** group);
            context.beginPath();
            let last = null;
            for (let j = 0; j < segments.length; j += 2) {
                if (segments[j] !== last) {
                    context.moveTo(segments[j][0], segments[j][1]);
                }
                context.lineTo(segments[j + 1][0], segments[j + 1][1]);
                last = segments[j + 1];
            }
            context.stroke();
        });
    }

    // A flat shape on the ground around a point, given in pixels across and ahead of a heading
    function groundShape(context, project, x, y, heading, scale, shape) {
        const fx = Math.cos(heading), fy = Math.sin(heading);
        context.beginPath();
        shape.forEach(([across, ahead], i) => {
            const [px, py] = project(x + (-fy * across + fx * ahead) / scale, y + (fx * across + fy * ahead) / scale);
            if (i === 0) context.moveTo(px, py); else context.lineTo(px, py);
        });
        context.closePath();
    }

    function drawMap(time, dt) {
        const context = mapContext;
        context.setTransform(map.ratio, 0, 0, map.ratio, 0, 0);
        context.clearRect(0, 0, map.width, map.height);
        if (!map.points.length || !map.fit) {
            return;
        }

        // The field drives round the lap while laps are being run (slower under yellow) and glides
        // to a stop when they aren't, and gaps glide to their new size. Before the start it
        // waits on the grid, two by two, and fans out into single file once it's away.
        const pace = mapStill || map.flag === 'checkered' ? 0
            : map.flag === 'sc' ? 0.5
            : document.body.classList.contains('racing') ? 1.6 : 1;
        map.go += ((raceMotion.driving(time * 1000) ? 1 : 0) - map.go) * (1 - Math.exp(-dt / 0.5));
        // Next Lap drives the leader round to the line, easing in and out, as the lap counter turns
        // over; on auto play the field cruises on at its own pace and glides to a stop on pause
        if (map.trip && pace) {
            const t = Math.min(1, (time * 1000 - map.trip.start) / map.trip.ms);
            map.phase = map.trip.from + (map.trip.to - map.trip.from) * (0.5 - Math.cos(Math.PI * t) / 2);
            if (t >= 1) map.trip = null;
        } else if (map.cruise) {
            map.phase += dt * pace * map.go / MAP_LAP_SECONDS;
        }
        map.grid += ((map.onGrid ? 1 : 0) - map.grid) * (1 - Math.exp(-dt / 0.9));
        const glide = 1 - Math.exp(-dt / 0.45);
        map.cars.forEach(car => { car.behind += (car.target - car.behind) * glide; });

        const camera = map.camera = currentCamera(time, dt);
        const project = projector(camera);
        const near = map.depth * 0.12;
        const look = key => MAP_VIEWS.track[key] + (MAP_VIEWS.follow[key] - MAP_VIEWS.track[key]) * camera.follow;

        // The ground: a grid fixed to the map, so it slides and turns with the camera
        const step = map.box.size / 9;
        const reach = map.box.size * 1.5;
        const left = Math.floor((map.box.cx - reach) / step) * step;
        const top = Math.floor((map.box.cy - reach) / step) * step;
        context.beginPath();
        for (let x = left; x <= map.box.cx + reach; x += step) {
            groundLine(context, project, near, x, top, x, map.box.cy + reach);
        }
        for (let y = top; y <= map.box.cy + reach; y += step) {
            groundLine(context, project, near, left, y, map.box.cx + reach, y);
        }
        context.strokeStyle = 'rgba(160, 210, 255, 0.07)';
        context.lineWidth = 1;
        context.stroke();

        // The track: a soft glow, the road, and dashes painted down the middle. The glow is drawn
        // solid on its own layer, then laid on faintly, so its overlaps don't show.
        const projected = map.points.map(([x, y]) => project(x, y));
        glowContext.setTransform(map.ratio, 0, 0, map.ratio, 0, 0);
        glowContext.clearRect(0, 0, map.width, map.height);
        strokeOutline(glowContext, projected, near, look('glow'), '#78c8ff');
        context.globalAlpha = 0.15;
        context.drawImage(glowLayer, 0, 0, map.width, map.height);
        context.globalAlpha = 1;
        strokeOutline(context, projected, near, look('road'), '#f2f5fa');
        strokeOutline(context, projected, near, look('dash'), '#64d2ff', 8);

        // Start/finish: a white line across the road, chequered up close
        const [startX, startY] = onTrack(0);
        const startHeading = headingAt(0);
        const half = look('line') / 2;
        const deep = look('lineDepth');
        if (project(startX, startY)[2] > near) {
            groundShape(context, project, startX, startY, startHeading, camera.scale,
                [[-half, 0], [half, 0], [half, deep], [-half, deep]]);
            context.fillStyle = '#fff';
            context.fill();
            if (camera.follow > 0.2) {
                context.globalAlpha = Math.min(1, (camera.follow - 0.2) * 1.5);
                context.fillStyle = '#111';
                const columns = 8;
                const cell = (half * 2) / columns;
                for (let row = 0; row < 2; row++) {
                    for (let column = row % 2; column < columns; column += 2) {
                        const x0 = -half + column * cell;
                        groundShape(context, project, startX, startY, startHeading, camera.scale,
                            [[x0, row * deep / 2], [x0 + cell, row * deep / 2], [x0 + cell, (row + 1) * deep / 2], [x0, (row + 1) * deep / 2]]);
                        context.fill();
                    }
                }
                context.globalAlpha = 1;
            }
        }

        // The cars, far ones first, players on top
        const following = map.view === 'track' ? 0 : Number(map.view);
        const cars = [];
        const gridSide = look('road') * 0.5 * map.grid / camera.scale;   // half a road, in map units
        map.cars.forEach((car, number) => {
            const laps = map.phase - car.behind;
            let [x, y] = onTrack(laps);
            if (gridSide > 0.001) {
                const heading = headingAt(laps);
                const side = car.order % 2 ? -gridSide : gridSide;
                x -= Math.sin(heading) * side;
                y += Math.cos(heading) * side;
            }
            const [px, py, z, shrink] = project(x, y);
            if (z > near) {
                cars.push({ car, number, laps, x, y, px, py, z, shrink });
            }
        });
        // The safety car, just ahead of the leader, while it's out (a virtual one has no car)
        if (map.flag === 'sc' && map.neutral !== 'vsc') {
            const leader = [...map.cars.values()].reduce((best, car) => (!best || car.behind < best.behind ? car : best), null);
            if (leader) {
                const laps = map.phase - leader.behind + 0.012;
                const [x, y] = onTrack(laps);
                const [px, py, z, shrink] = project(x, y);
                if (z > near) {
                    cars.push({ car: { slot: 0, safetyCar: true }, number: 'SC', laps, x, y, px, py, z, shrink });
                }
            }
        }
        cars.sort((a, b) => (a.car.slot ? 1 : 0) - (b.car.slot ? 1 : 0) || b.z - a.z);
        const flatten = Math.cos(camera.tilt);

        cars.forEach(({ car, number, laps, x, y, px, py, shrink }) => {
            if (car.safetyCar) {
                // Amber with lights flashing on its roof, and an SC tag
                const flash = Math.floor(time * 4) % 2;
                context.beginPath();
                context.arc(px, py, look('car') * 1.25 * shrink, 0, Math.PI * 2);
                context.fillStyle = '#ffd60a';
                context.shadowColor = flash ? '#ffd60a' : '#ff9f0a';
                context.shadowBlur = 12;
                context.fill();
                context.shadowBlur = 0;
                context.lineWidth = 1.5;
                context.strokeStyle = flash ? '#fff' : '#ff9f0a';
                context.stroke();
                const tag = Math.min(1.2, Math.max(0.8, shrink));
                context.font = `600 ${11 * tag}px ${mapFont}`;
                const w = context.measureText('SC').width + 12 * tag;
                const h = 16 * tag;
                const tagY = py - look('car') * 1.25 * shrink - 6 * tag - h;
                context.beginPath();
                context.roundRect(px - w / 2, tagY, w, h, h / 2);
                context.fillStyle = '#ffd60a';
                context.fill();
                context.fillStyle = '#1c1c1e';
                context.textAlign = 'center';
                context.textBaseline = 'middle';
                context.fillText('SC', px, tagY + h / 2 + 0.5);
                return;
            }
            if (!car.slot) {
                context.beginPath();
                context.arc(px, py, look('car') * shrink, 0, Math.PI * 2);
                context.fillStyle = car.leader ? mapColors.leader : '#fff';
                context.fill();
                context.lineWidth = car.leader ? 1.5 : 1;
                context.strokeStyle = car.leader ? '#fff' : 'rgba(0, 0, 0, 0.45)';
                context.stroke();
                return;
            }
            const color = mapColors[car.slot];
            const size = look('player');

            // A ring rippling out across the ground
            const ripple = mapStill ? 0.5 : (time % 1.8) / 1.8;
            const ring = size * (1 + 1.6 * ripple) * shrink;
            context.beginPath();
            context.ellipse(px, py, ring, ring * shrink * flatten, 0, 0, Math.PI * 2);
            context.fillStyle = color;
            context.globalAlpha = 0.5 * (1 - ripple);
            context.fill();
            context.globalAlpha = 1;

            if (car.slot === following && camera.follow > 0.5) {
                // The followed car: a navigation arrow on the road, pointing the way it's going
                const heading = headingAt(laps);
                groundShape(context, project, x, y, heading, camera.scale,
                    [[0, size * 2.1], [size * 1.4, -size * 1.3], [0, -size * 0.55], [-size * 1.4, -size * 1.3]]);
                context.shadowColor = color;
                context.shadowBlur = 16;
                context.fillStyle = color;
                context.fill();
                context.shadowBlur = 0;
                context.lineWidth = 2.5;
                context.strokeStyle = '#fff';
                context.stroke();
                return;
            }

            context.beginPath();
            context.arc(px, py, size * shrink, 0, Math.PI * 2);
            context.fillStyle = color;
            context.fill();
            context.lineWidth = 2;
            context.strokeStyle = '#fff';
            context.stroke();

            // Its number on a tag standing above it
            const tag = Math.min(1.2, Math.max(0.8, shrink));
            context.font = `600 ${11 * tag}px ${mapFont}`;
            const label = `#${number}`;
            const w = context.measureText(label).width + 12 * tag;
            const h = 17 * tag;
            const tagY = py - size * shrink - 6 * tag - h;
            context.beginPath();
            context.roundRect(px - w / 2, tagY, w, h, h / 2);
            context.fillStyle = color;
            context.fill();
            context.lineWidth = 1.5;
            context.strokeStyle = 'rgba(255, 255, 255, 0.85)';
            context.stroke();
            context.fillStyle = '#fff';
            context.textAlign = 'center';
            context.textBaseline = 'middle';
            context.fillText(label, px, tagY + h / 2 + 0.5);
        });

        // Fade the far ground out toward the horizon, more so the further the view tilts
        context.globalCompositeOperation = 'destination-in';
        const fade = context.createLinearGradient(0, 0, 0, map.height);
        fade.addColorStop(0, 'rgba(0, 0, 0, 0)');
        map.fogShown += (map.fog - map.fogShown) * Math.min(1, dt * 0.4);
        fade.addColorStop(Math.min(0.85, 0.1 + 0.32 * camera.follow + map.fogShown * 0.35), '#000');
        fade.addColorStop(0.92, '#000');
        fade.addColorStop(1, 'rgba(0, 0, 0, 0.35)');
        context.fillStyle = fade;
        context.fillRect(0, 0, map.width, map.height);
        context.globalCompositeOperation = 'source-over';

        // The speed trace, fading in as the camera reaches the car it follows
        if (following && camera.follow > 0.3) {
            const car = [...map.cars.values()].find(c => c.slot === following);
            if (car) {
                drawSpeedTrace(context, map.phase - car.behind, mapColors[following], Math.min(1, (camera.follow - 0.3) / 0.5));
            }
        }
    }

    let lastMapFrame = 0;
    function mapFrame(now) {
        const dt = lastMapFrame ? Math.min(0.1, (now - lastMapFrame) / 1000) : 0;
        lastMapFrame = now;
        drawMap(now / 1000, dt);
        requestAnimationFrame(mapFrame);
    }
    requestAnimationFrame(mapFrame);

    const legendEntries = new Map();   // car number -> the pit wall row's parts

    function legendEntry(car) {
        if (legendEntries.has(car.number)) {
            return legendEntries.get(car.number);
        }
        const item = document.createElement('li');
        item.className = `pit-player player-${car.ai_or_player}`;
        const entry = {};
        ['place', 'name', 'gap', 'time', 'sectors', 'delta'].forEach(part => {
            entry[part] = document.createElement('span');
            entry[part].className = `pit-player-${part}`;
        });
        entry.sectorTimes = [0, 1, 2].map(() => el('span', 'sector-time'));
        entry.sectors.append(...entry.sectorTimes);
        item.append(entry.place, entry.name, entry.gap, entry.time, entry.sectors, entry.delta);
        mapLegend.appendChild(item);
        legendEntries.set(car.number, entry);
        return entry;
    }

    function renderMap(data) {
        if (!map.points.length || data.cars.length === 0) {
            return;
        }
        const lapsRun = data.lap - 1;
        const lapTime = lapsRun > 0 ? data.cars[0].total_race_time / lapsRun : data.lap_time || DEFAULT_LAP_TIME;

        // Gap to the leader from total race time, which is right even before the first lap
        const leaderTime = data.cars[0].total_race_time;
        const gapOf = car => car.total_race_time - leaderTime;

        // How many laps each car is behind the leader. Cars are in race order, so each one
        // sits at least a little behind the car ahead; the map glides them there.
        map.flag = data.flag;
        map.neutral = data.neutral;
        backdrop.setPace(data.flag === 'sc' ? 0.5 : data.flag === 'checkered' ? 0.35 : 1);

        // A lap run sets the field driving for a moment; before the first one it waits on the grid
        map.onGrid = lapsRun === 0;
        if (map.onGrid) {
            raceMotion.halt();
            map.phase = -0.006;          // pole just behind the line
            map.trip = null;
            map.cruise = false;
            backdrop.toGrid();
        } else if (map.lap !== null && data.lap > map.lap) {
            raceMotion.drive(DRIVE_AFTER_LAP_MS);
            map.cruise = document.body.classList.contains('racing');
            if (map.cruise) {
                map.trip = null;
            } else {
                // Next Lap: on round to the line (at least a quarter of a lap, wherever auto play left it)
                const from = map.phase;
                const to = Math.ceil(from + 0.25);
                map.trip = { from, to, start: performance.now(), ms: Math.max(500, 1200 * (to - from)) };
            }
        } else if (map.lap === null || data.lap !== map.lap) {
            map.phase = data.lap - 1;    // opened mid-race, or looking back through the laps: the field at the line
            map.trip = null;
            map.cruise = false;
        }
        map.lap = data.lap;

        let previous = -Infinity;
        const spacing = map.onGrid ? MAP_GRID_SPACING : MAP_MIN_SPACING;
        const running = data.cars.filter(car => !car.out);
        data.cars.filter(car => car.out).forEach(car => map.cars.delete(car.number));   // out of the race: off the track
        running.forEach((car, index) => {
            const behind = Math.max(gapOf(car) / lapTime, previous + spacing);
            previous = behind;
            const shown = map.cars.get(car.number);
            if (shown) {
                shown.target = behind;
                shown.leader = index === 0;
                shown.order = index;
            } else {
                map.cars.set(car.number, { behind, target: behind, leader: index === 0, order: index, slot: isPlayer(car) ? car.ai_or_player : 0 });
            }
        });
        backdrop.setField(running.map(car => ({ number: car.number, behind: map.cars.get(car.number).target, slot: map.cars.get(car.number).slot })));

        // Left: the leader and the fastest lap (the lap is the timing's, the flag race control's)
        setMarquee(document.getElementById('map-leader'), data.cars[0].name);
        const fastest = data.fastest_lap;
        document.getElementById('pit-fastest-time').textContent = fastest ? lapText(fastest.time) : '--.---';
        setMarquee(document.getElementById('pit-fastest-name'), fastest ? `${fastest.name} · L${fastest.lap}` : '--');

        // Right: each player's place, name, gap, and last lap in timing colors
        data.cars
            .map((car, index) => ({ car, place: index + 1 }))
            .filter(({ car }) => isPlayer(car))
            .sort((a, b) => a.car.ai_or_player - b.car.ai_or_player)
            .forEach(({ car, place }) => {
                const entry = legendEntry(car);
                entry.place.textContent = `P${place}`;
                setMarquee(entry.name, car.name);
                entry.gap.textContent = place === 1 ? 'Leader' : `+${gapText(gapOf(car))}`;
                entry.time.textContent = car.last_lap ? lapText(car.last_lap) : '--.---';
                entry.time.className = `pit-player-time lap-time ${lapColor(car, fastest)}`;
                // Each sector in its timing color, and the last lap against the car's best
                entry.sectorTimes.forEach((chip, i) => {
                    chip.textContent = car.sectors ? car.sectors[i].toFixed(2) : '--.--';
                    chip.className = `sector-time ${sectorColor(car, i, data.best_sectors)}`;
                });
                const delta = deltaToBest(car);
                entry.delta.textContent = `Δ ${delta.text}`;
                entry.delta.className = `pit-player-delta ${delta.color}`;
            });
    }

    function renderPlayerCards(cars) {
        playerCards.forEach(card => {
            const car = cars.find(c => c.number === card.number);
            if (!car) {
                return;
            }
            card.car = car;
            // First name small, last name big; one-word names go big
            const { first, last } = splitName(car.name);
            card.first.textContent = first;
            if (card.who) card.who.textContent = [car.flag, car.age].filter(Boolean).join(' ');   // a page from before
            if (card.nameBox) card.nameBox.dataset.driver = car.name;                             // opens the driver card
            fitName(card.last, last);
            renderTires(card, car);
            renderPitWindow(card, car);
            const data = raceData || {};
            const refuel = !(data.rules && data.rules.refuel === false);
            setMeter(card.fuelBar, card.fuelText, car.fuel_level, refuel ? LOW_FUEL : -1);   // no refuelling: never "low"
            setMarquee(card.fuelLaps, refuel ? `${car.fuel_laps} laps` : 'to the flag');     // scrolls where it doesn't fit
            renderCompounds(card, car, data);
            card.radios.forEach(radio => {
                radio.checked = Number(radio.value) === car.push_tire;
                radio.disabled = Boolean(car.out);
            });
            // Auto-strategy: the planner's level is lit in the accent and tagged Auto
            card.strategy.classList.toggle('is-auto', Boolean(car.auto_strategy));
            setSwitch(card.autoStrategySwitch, Boolean(car.auto_strategy));
            setSwitch(card.autoPitSwitch, autoPitOn(card));
            if (card.autoStrategySwitch) card.autoStrategySwitch.disabled = Boolean(car.out);
            if (card.autoPitSwitch) card.autoPitSwitch.disabled = Boolean(car.out);
            showDockSwitches();
            // NASCAR: a car out of the race has nothing left to do
            if (card.section) card.section.classList.toggle('is-out', Boolean(car.out));
            // Auto Pit on: the Pit button shows, in green, the lap the car will stop on by itself
            if (card.section) card.section.classList.toggle('is-auto-pit', autoPitOn(card) && !car.out);
            card.pitButton.disabled = Boolean(car.out);
            if (car.out) {
                card.pitButton.firstElementChild.textContent = `Out · lap ${car.out_lap}`;
                if (card.pitCost) card.pitCost.textContent = '';
                card.pitButton.title = `Out of the race: ${outWhy(car)}`;
            }
        });
    }

    // ---- Pit window ----
    // A bar from now to the stop after next (or the flag): the window for the next stop
    // shaded (green while it's open, red when the tires or fuel are about to give out), a
    // white tick at the ideal lap, and a grey tick at the stop after it. The Pit button says
    // what stopping right now would cost.

    function renderPitWindow(card, car) {
        const plan = car.pit_window;
        if (!plan || !raceData || car.out) {
            return;
        }
        const { root, bar, open, ideal, text } = card.window;
        const run = raceData.lap - 1;                          // laps run so far
        const end = plan.later && plan.later.length ? plan.later[0] : raceData.lap_count;
        const share = lap => Math.max(0, Math.min(1, (lap - run) / Math.max(1, end - run)));
        card.window.later.forEach(tick => tick.remove());
        card.window.later = [];

        if (!plan.stops) {
            open.style.left = '0%';
            open.style.width = '100%';
            ideal.hidden = true;
            text.textContent = 'No stop';
            root.dataset.state = 'clear';
            root.title = 'Enough tires and fuel to reach the flag';
        } else {
            open.style.left = `${share(plan.open) * 100}%`;
            open.style.width = `${Math.max(1.5, (share(plan.close) - share(plan.open)) * 100)}%`;
            ideal.hidden = false;
            ideal.style.left = `${share(plan.ideal) * 100}%`;
            plan.later.forEach(lap => {
                const tick = el('span', 'pit-window-later');
                tick.style.left = `${share(lap) * 100}%`;
                bar.appendChild(tick);
                card.window.later.push(tick);
            });
            const urgent = plan.close - run <= 2;
            const isOpen = plan.open <= run;
            text.textContent = plan.ideal <= run ? 'Box now' : `${isOpen ? 'Now' : `L${plan.open}`}–${plan.close}`;
            root.dataset.state = urgent ? 'urgent' : isOpen ? 'open' : 'waiting';
            root.title = `Next stop between lap ${Math.max(plan.open, run)} and lap ${plan.close}, ideally after lap ${plan.ideal}`
                + (plan.later.length ? `; then after laps ${plan.later.join(', ')}` : '')
                + ` · ${plan.stops} stop${plan.stops > 1 ? 's' : ''} to go`;
        }

        // The button says Pit and what a stop right now would cost; with Auto Pit on, after that,
        // in green with the dock's Auto Pit symbol, the lap the car will stop on by itself
        const lost = plan.place_if_stop - plan.place;
        const due = !plan.stops ? 'No stop' : plan.ideal <= run ? 'This lap' : `Lap ${plan.ideal}`;
        card.pitButton.firstElementChild.textContent = 'Pit';
        if (card.pitCost) card.pitCost.textContent = lost > 0 ? `−${lost} place${lost > 1 ? 's' : ''}` : 'No places lost';
        if (card.pitAuto) card.pitAuto.lastElementChild.textContent = due;
        card.pitButton.title = `Stopping now: P${plan.place} → about P${plan.place_if_stop}`
            + (autoPitOn(card) ? ` · Auto Pit: ${plan.stops ? `stops ${plan.ideal <= run ? 'this lap' : `on lap ${plan.ideal}`}, or sooner if it runs low` : 'no stop needed'}` : '');
    }

    // ---- Tire diagram ----
    // Each tire's temperature comes from the air, the push level, the weather (a heatwave
    // cooks them, snow and rain keep them cold), how worn it is, and fresh tires warming up
    // over their first laps. The corners that work hardest run hotter and wear faster: the
    // right side on an oval (they turn left all day), the fronts on a road course.

    const TIRE_WEATHER = { 'Heatwave': 22, 'Sandstorm': 8, 'Sunny': 4, 'Partly Cloudy': 0, 'Cloudy': -4, 'Fog': -6,
                           'Rain': -14, 'Thunderstorm': -14, 'Hail': -16, 'Downpour': -20, 'Typhoon': -22, 'Snow': -26, 'Blizzard': -34 };
    const CORNER_WORK = {   // how hard each corner works: front left, front right, rear left, rear right
        'Oval': [0.85, 1.18, 0.82, 1.15],
        'road': [1.08, 1.12, 0.92, 0.88]
    };
    const TEMP_STATES = [   // degrees C up to which each state holds, and its color
        [70, 'Cold', 'is-cold'], [82, 'Cool', 'is-cool'], [105, 'Ideal', 'is-good'],
        [115, 'Hot', 'is-hot'], [Infinity, 'Too hot', 'is-overheat']
    ];
    const tempState = celsius => TEMP_STATES.find(([limit]) => celsius < limit);

    function tireCorners(car, track) {
        const work = CORNER_WORK[track.series] || CORNER_WORK.road;
        const air = (track.weather.temperature - 32) * 5 / 9;
        let base = 72 + (car.push_tire || 3) * 5 + (air - 20) * 0.5 + (TIRE_WEATHER[track.weather.condition] || 0);
        base += (100 - car.tire_life) * 0.08;                  // worn tires run hotter
        base -= car.tire_age <= 0 ? 22 : car.tire_age === 1 ? 9 : 0;   // fresh tires are cold
        return work.map((factor, i) => ({
            life: Math.max(0, Math.min(100, 100 - (100 - car.tire_life) * factor)),
            temp: base + (factor - 1) * 40 + Math.sin(car.tire_age * 1.7 + i * 2.1) * 1.5
        }));
    }

    // Formula 1's tires: the compound on the car, and the switch for the next set (Auto, S, M, H)
    const COMPOUND_NAMES = { S: 'Soft', M: 'Medium', H: 'Hard' };
    const WET_SKIES = ['Rain', 'Downpour', 'Thunderstorm', 'Typhoon', 'Hail', 'Snow', 'Blizzard'];
    const WET_TRACKS = ['Wet', 'Flooded', 'Snowy', 'Icy'];
    function renderCompounds(card, car, data) {
        const has = Boolean(car.compound);
        const wet = car.tread === 'wet';
        if (card.compound) {
            card.compound.hidden = !(has || wet);
            if (has || wet) {
                // wet-weather tires show as W, whatever compound is under them
                card.compound.textContent = wet ? 'W' : car.compound;
                card.compound.dataset.compound = wet ? 'W' : car.compound;
                card.compound.title = (wet ? 'Wet-weather tires' : `${COMPOUND_NAMES[car.compound]}s`)
                    + (car.wrong_tires ? ` · the wrong tires for a ${wet ? 'dry' : 'wet'} track` : '')
                    + (car.needs_compound ? ' · still to run a second compound' : '');
                card.compound.classList.toggle('is-owed', Boolean(car.wrong_tires || (car.needs_compound && data.lap > data.lap_count * 0.5)));
            }
        }
        if (card.compoundSwitch) {
            // wet tires (and, without compounds, the choice at all) are offered when there's rain about:
            // on the track now, in the forecast, or already on the car
            const weather = (data.track && data.track.weather) || {};
            const rainAbout = wet || car.wrong_tires || Boolean(car.next_tread) || WET_TRACKS.includes(weather.surface)
                || (data.forecast || []).some(change => WET_SKIES.includes(change.condition));
            card.compoundSwitch.hidden = !(has || rainAbout);
            card.compoundSwitch.classList.toggle('is-tight', has);     // with compounds, every choice goes by its letter
            if (has || rainAbout) {
                // on the grid the switch picks the tires to start on, so the one on the car is lit
                const onGrid = data.lap === 1;
                const picked = onGrid ? (wet ? 'W' : car.compound || 'D')
                    : car.next_tread === 'wet' ? 'W' : has ? (car.next_compound || '') : car.next_tread === 'dry' ? 'D' : '';
                card.compoundSwitch.setAttribute('aria-label', onGrid ? 'Start on' : 'Next tires');
                const heading = card.compoundSwitch.querySelector('.next-tires-label');
                if (heading) heading.textContent = onGrid ? 'Start on' : 'Next';
                card.compoundSwitch.querySelectorAll('.mini-option').forEach(button => {
                    const choice = button.dataset.compound;
                    button.setAttribute('aria-pressed', String(choice === picked));
                    button.hidden = (onGrid && choice === '') || (choice === 'W' && !rainAbout)
                        || (choice === 'D' && has) || (!has && Boolean(COMPOUND_NAMES[choice]));
                });
            }
        }
    }

    // NASCAR's stages: which one is being run and where it ends, and who won the ones already run
    function stageText(data) {
        const stages = data.stages;
        const total = stages.ends.length + 1;
        const now = stages.now > stages.ends.length
            ? `Final stage · to the flag`
            : `${stages.now} of ${total} · ends lap ${stages.ends_on}`;
        const won = (stages.winners || []).map(stage => `S${stage.stage} ${stage.name.split(' ').pop()}`);
        return won.length ? `${now} · ${won.join(', ')}` : now;
    }

    function compoundText(car) {
        if (!car.compound) return '';
        const used = (car.compounds_used || []).join(' → ');
        return car.needs_compound ? `${used} only · a second still to run` : used;
    }

    function renderTires(card, car) {
        const track = raceData && raceData.track;
        if (!track) {
            return;
        }
        const corners = tireCorners(car, track);
        corners.forEach((corner, i) => card.tires.set(i, corner.life, corner.temp, tempState(corner.temp)[2]));
        const average = corners.reduce((sum, corner) => sum + corner.temp, 0) / 4;
        const [, label, color] = tempState(average);
        card.tireText.textContent = `${car.tire_life.toFixed(0)}%`;
        card.tireText.className = `tire-value ${car.tire_life <= LOW_TIRE ? 'is-bad' : ''}`;
        // the laps the tires have left, short enough to sit beside the compound and the share
        setMarquee(card.tireLaps, `${car.tire_laps} laps`);
        card.tireLaps.title = `About ${car.tire_laps} laps left on these tires`;
        card.tempText.textContent = tireTempText(average);
        card.tempText.className = `tire-value tire-temp ${color}`;
        card.tempState.textContent = label;
    }

    // A last name too long for its space shrinks to fit (down to 14px, then ends in "…")
    function fitName(element, text) {
        if (element.textContent !== text) {
            element.textContent = text;
        }
        element.style.fontSize = '';
        const needed = element.scrollWidth;
        const room = element.clientWidth;
        if (needed > room && room > 0) {
            let size = Math.floor(parseFloat(getComputedStyle(element).fontSize) * room / needed);
            element.style.fontSize = `${Math.max(14, size)}px`;
            // Letters don't shrink quite in proportion, so step down until it truly fits
            while (element.scrollWidth > element.clientWidth && size > 14) {
                size -= 1;
                element.style.fontSize = `${size}px`;
            }
        }
    }

    function setMeter(bar, text, value, low) {
        const percent = Math.max(0, Math.min(100, value));
        bar.style.width = `${percent}%`;
        bar.classList.toggle('is-low', value <= low);
        text.textContent = `${value.toFixed(0)}%`;
    }

    // Race control, top right of the timing window: the latest official notice in the style
    // of an F1 race control screen ("SAFETY CAR DEPLOYED", "TRACK LIMITS · CAR 22 ..."), or
    // TRACK CLEAR when there's nothing new. A message from your own button presses (a pit
    // call, say) takes its place until the next lap.
    const CONTROL_KINDS = new Set(['control', 'weather']);
    function renderFeed(allEvents) {
        feed.classList.toggle('is-alert', Boolean(feedAlert));
        const events = allEvents.filter(event => CONTROL_KINDS.has(event.kind));
        const lapsRun = raceData ? raceData.lap - 1 : 0;
        const latest = events[events.length - 1];
        const recent = latest && lapsRun - latest.lap <= 3 ? latest : null;
        const nodes = [];
        if (feedAlert) {
            feed.dataset.code = '';
            nodes.push(document.createTextNode(feedAlert));
        } else if (recent) {
            feed.dataset.code = recent.kind === 'weather' ? 'weather' : recent.code || '';
            nodes.push(el('span', 'control-flag'), document.createTextNode(recent.kind === 'control' ? controlText(recent.text) : recent.text));
        } else {
            feed.dataset.code = raceData && raceData.flag === 'sc' ? 'sc_out' : 'clear';
            nodes.push(el('span', 'control-flag'), document.createTextNode(raceData && raceData.flag === 'sc'
                ? (raceData.neutral === 'vsc' ? 'Virtual safety car' : 'Safety car') : 'Track clear'));
        }
        setMarquee(feed, nodes);

        // Hovering shows race control's recent notices
        feed.title = events.slice(-10).reverse().map(event => `Lap ${event.lap} · ${event.kind === 'control' ? controlText(event.text) : event.text}`).join('\n');

        if (feed.dataset.marqueeText !== lastFeedText) {
            lastFeedText = feed.dataset.marqueeText;
            feed.classList.remove('is-fresh');
            void feed.offsetWidth;  // restart the fade-in animation
            feed.classList.add('is-fresh');
        }
    }

    function showFeedAlert(message) {
        feedAlert = message;
        if (raceData) {
            renderFeed(raceData.events || []);
        }
    }

    // ---- Right-side tabs: Play, Log, Brief ----

    const rightSide = document.querySelector('.side-right');
    const playPanel = document.getElementById('panel-play');
    const tabs = [...document.querySelectorAll('.tab[data-tab]')];
    let activeTab = 'play';

    // Log and Brief take the same height as the two player cards
    function measurePanels() {
        if (!playPanel.hidden && playPanel.offsetHeight) {
            rightSide.style.setProperty('--panel-height', `${playPanel.offsetHeight}px`);
        }
    }

    // A blinking red dot on the Feed and Radio tabs when something new came in while you were
    // looking elsewhere, like the finished board's Feed tab. For the Radio, only what's about
    // your cars and race control's notices count, not every driver's chatter.
    const tabDot = tab => {
        if (!tab) return null;
        const dot = el('span', 'tab-new');
        dot.hidden = true;
        dot.setAttribute('aria-label', 'New');
        tab.append(dot);
        return dot;
    };
    const feedDot = tabDot(sideTabs.find(tab => tab.dataset.side === 'feed'));
    const radioDot = tabDot(document.getElementById('tab-log'));
    let feedSeen = null;
    let radioSeen = null;
    function markNew(data) {
        if (!data) return;
        const posts = (data.feed || []).length;
        const notices = (data.events || []).filter(event => event.player || event.kind === 'control').length;
        if (feedSeen === null || (feedCard && !feedCard.hidden)) feedSeen = posts;
        if (radioSeen === null || activeTab === 'log') radioSeen = notices;
        if (feedDot) feedDot.hidden = posts <= feedSeen;
        if (radioDot) radioDot.hidden = notices <= radioSeen;
    }

    function showTab(name) {
        measurePanels();
        activeTab = name;
        localStorage.setItem('rightTab', name);
        tabs.forEach(tab => {
            const on = tab.dataset.tab === name;
            tab.setAttribute('aria-selected', String(on));
            document.getElementById(`panel-${tab.dataset.tab}`).hidden = !on;
        });
        refitMarquees();
        if (raceData) {
            renderLog(raceData, true);
            renderBrief(raceData);
            markNew(raceData);
        }
    }

    tabs.forEach(tab => tab.addEventListener('click', () => showTab(tab.dataset.tab)));
    window.addEventListener('resize', measurePanels);

    // ---- Race log ----
    // Who on a player's team is talking: the engineer, or (event.role) one of these
    const TEAM_TAGS = { chief: 'crew chief', spotter: 'spotter', strategist: 'strategist', boss: 'team boss' };

    const raceLog = document.getElementById('race-log');
    const logOptions = [...document.querySelectorAll('#panel-log .mini-option')];
    let logFilter = 'all';
    let loggedCount = -1;

    logOptions.forEach(option => option.addEventListener('click', () => {
        logFilter = option.dataset.filter;
        logOptions.forEach(other => other.setAttribute('aria-pressed', String(other === option)));
        if (raceData) {
            renderLog(raceData, true);
        }
    }));

    function renderLog(data, force = false) {
        const events = data.events || [];
        if (activeTab !== 'log') {
            return;
        }
        if (!force && events.length === loggedCount) {
            tickAgo(raceLog, data.cars.length ? data.cars[0].total_race_time : 0);   // the times move on
            return;
        }
        loggedCount = events.length;
        const now = data.cars.length ? data.cars[0].total_race_time : 0;
        // the lap (the local time at the track on hover)
        const lapCell = event => {
            const cell = el('span', 'log-lap', lapLabel(event.lap));
            cell.title = agoLabel(event, data.track).title;
            return cell;
        };
        const slots = new Map(data.cars.map(car => [car.number, car.ai_or_player]));
        // Newest lap first, but within a lap in the order things were said, so conversations read top to bottom
        const shown = events
            .map((event, index) => ({ event, index }))
            .filter(({ event }) => logFilter === 'all' || (logFilter === 'mine' ? event.player : CONTROL_KINDS.has(event.kind)))
            .sort((a, b) => b.event.lap - a.event.lap || a.index - b.index)
            .map(({ event }) => event);

        raceLog.replaceChildren(...shown.map(event => {
            const item = el('li', `log-item kind-${event.kind}`);
            if (event.player) {
                item.classList.add('is-player', `player-${slots.get(event.car)}`);
            }
            if (event.kind === 'radio') {
                item.classList.add(`mood-${event.mood}`);
                // who on one caption line (the name, then their role, plain), the words under it
                const text = el('span', 'log-text');
                const who = el('span', 'radio-who');
                const role = event.engineer ? TEAM_TAGS[event.role] || 'engineer' : 'driver';
                const speaker = el('span', 'radio-speaker', event.speaker);
                // the speaker in their team's color, as the timing shows the team
                const carOf = raceData && (raceData.cars || []).find(car => car.number === event.car);
                if (carOf) speaker.style.color = teamColor(carOf);
                who.append(speaker, ` · ${role}`);
                text.append(who, el('span', 'radio-quote', `“${event.text}”`));
                item.append(lapCell(event), el('span', 'log-dot'), text);
                return item;
            }
            item.append(lapCell(event), el('span', 'log-dot'), el('span', 'log-text', event.kind === 'control' ? controlText(event.text) : event.text));
            return item;
        }));
        tickAgo(raceLog, now);
        if (!shown.length) {
            raceLog.append(el('li', 'log-empty', { all: 'Nothing yet.', mine: 'Nothing about your cars yet.', control: 'No notices from race control yet.' }[logFilter]));
        }
    }

    // ---- Race brief ----

    const brief = document.getElementById('race-brief');

    function briefRow(label, value, valueClass = '') {
        const row = el('div', 'brief-row');
        row.append(el('span', 'brief-label', label));
        const cell = el('span', `brief-value ${valueClass}`);
        // Text in parts ("31.021 · Sebastian Alonso") only breaks between the parts, never inside one
        const parts = typeof value === 'string' ? value.split(' · ') : null;
        if (parts && parts.length > 1) {
            parts.forEach((text, i) => {
                cell.append(el('span', 'brief-part', i < parts.length - 1 ? `${text} ·` : text));
                if (i < parts.length - 1) cell.append(' ');
            });
        } else {
            (Array.isArray(value) ? value : [value]).forEach(part => cell.append(part));
        }
        row.append(cell);
        return row;
    }

    function renderBrief(data) {
        if (activeTab !== 'brief' || !data.track) {
            return;
        }
        const lapsToGo = Math.max(0, data.lap_count - data.lap + 1);
        const events = data.events || [];
        const weather = data.track.weather;

        // who holds each of the three fastest sectors ("Norris · Leclerc · Norris"), and the next change of weather
        const holders = (data.best_sectors || []).map(best => best && data.cars.find(car => car.number === best.number));
        const sectorHolders = holders.length === 3 && holders.every(Boolean) ? holders.map(car => surname(car.name)).join(' · ') : '';
        const nextWeather = (data.forecast || []).find(change => change.lap >= data.lap - 1);
        const mostStagePoints = data.stages ? data.cars.reduce((best, car) => ((car.stage_points || 0) > (best.stage_points || 0) ? car : best), data.cars[0]) : null;

        // Only what the rest of the screen doesn't show: the lap, the leader, the fastest lap,
        // the weather, the clock and the flag are each shown once, elsewhere
        const race = el('section', 'brief-section');
        race.append(
            el('h3', 'brief-heading', 'Race'),
            ...(weather.pace ? [briefRow('Conditions', `+${(weather.pace * (data.scale || 1)).toFixed(1)} s a lap · tires ×${weather.wear.toFixed(2)} · crashes ×${weather.crash.toFixed(1)}`, weather.extreme ? 'is-red' : '')] : []),
            ...(data.stages ? [briefRow('Stage', stageText(data))] : []),
            ...(mostStagePoints && (mostStagePoints.stage_points || 0) > 0 ? [briefRow('Most stage points', `${mostStagePoints.stage_points} · ${surname(mostStagePoints.name)}`)] : []),
            briefRow('Crashes', String(events.filter(event => event.kind === 'crash').length)),
            briefRow('Safety cars', String(events.filter(event => event.code === 'sc_out').length) + (data.safety_car ? ` · out, ${data.safety_car} lap${data.safety_car > 1 ? 's' : ''} left` : '')),
            briefRow('Pit stops', String(events.filter(event => event.kind === 'pit' || (event.kind === 'penalty' && !event.compound)).length)),
            briefRow('Lead changes', String(data.lead_changes || 0)),
            ...(sectorHolders ? [briefRow('Fastest sectors', sectorHolders)] : []),
            briefRow('Weather ahead', nextWeather ? `${nextWeather.condition} from lap ${nextWeather.lap + 1}${nextWeather.lap + 1 > data.lap ? ` · in ${plural(nextWeather.lap + 1 - data.lap, 'lap')}` : ''}` : 'No change forecast')
        );

        // The players' two cars side by side, a column each, so every figure is on screen at once and
        // one car reads against the other. Only what the player cards and the timing don't already show.
        const cars = data.cars.map((car, index) => ({ car, place: index + 1 })).filter(({ car }) => isPlayer(car))
            .sort((a, b) => a.car.ai_or_player - b.car.ai_or_player);
        const duo = el('section', 'brief-section');
        const grid = el('div', 'brief-duo');
        const heads = cars.map(({ car, place }) => {
            // the column's head is the driver, in their colour; a click opens their card
            const head = el('span', `brief-head player-${car.ai_or_player}`);
            head.append(linkDriver(el('span', 'brief-place', surname(car.name)), car));
            return head;
        });
        grid.append(el('span', 'brief-label', ''), ...heads);
        const leader = data.cars[0];
        const figures = cars.map(({ car, place }) => {
            const onBoard = Math.min(car.tire_laps, car.fuel_laps);
            const stopsNeeded = onBoard >= lapsToGo ? 0 : Math.ceil((lapsToGo - onBoard) / Math.max(1, car.stint_laps));
            const moved = car.grid ? car.grid - place : 0;
            const sectors = (car.best_sectors || []).filter(time => typeof time === 'number');
            const mate = (cars.find(other => other.car !== car) || {}).car;
            const stint = (car.stints || [])[(car.stints || []).length - 1];
            const gone = Boolean(car.out);
            return {
                'Place': [`P${place}`],
                'Started': car.grid ? [`P${car.grid} · ${moved > 0 ? `+${moved}` : moved < 0 ? `−${-moved}` : '0'}`, moved > 0 ? 'is-good' : ''] : null,
                'Best place': car.best_place ? [`P${car.best_place}`] : null,
                'Laps led': [String(car.laps_led || 0)],
                'To teammate': mate && !gone && !mate.out ? [`${car.total_race_time <= mate.total_race_time ? '−' : '+'}${Math.abs(car.total_race_time - mate.total_race_time).toFixed(1)} s`] : null,
                'Stops': [car.stops ? `${car.stops} · ${Math.round(car.pit_lost || 0)} s` : '0'],
                'Tire age': stint && !gone ? [plural(stint.to - stint.from + 1, 'lap')] : null,
                'Stage points': data.stages ? [String(car.stage_points || 0)] : null,
                'Stint': data.mode === 'endurance' && car.stint_time !== undefined && !gone
                    ? [raceText(car.stint_time).replace(/\.\d$/, ''), car.stint_time > 2 * 3600 ? 'is-warn' : ''] : null,
                'Best lap': [car.best_lap ? lapText(car.best_lap) : '--'],
                'Ideal lap': sectors.length === 3 && car.best_lap ? [lapText(sectors[0] + sectors[1] + sectors[2])] : null,
                'Lap vs leader': car !== leader && car.last_lap && leader.last_lap && !gone
                    ? [`${car.last_lap >= leader.last_lap ? '+' : '−'}${Math.abs(car.last_lap - leader.last_lap).toFixed(3)}`] : null,
                'Compounds': car.compound ? [(car.compounds_used || [car.compound]).join(' → '), car.needs_compound ? 'is-warn' : '', compoundText(car)] : null,
                'Next stop': gone ? null : [stopsNeeded === 0 ? 'None' : onBoard <= 0 ? 'Now' : `~${plural(onBoard, 'lap')}`, stopsNeeded && onBoard <= 3 ? 'is-red' : ''],
                'Stops left': gone ? null : [String(stopsNeeded)]
            };
        });
        Object.keys(figures[0] || {}).forEach(label => {
            if (figures.every(car => !car[label])) return;            // a row neither car has anything for
            grid.append(el('span', 'brief-label', label));
            figures.forEach(car => {
                const [text, kind, title] = car[label] || ['--', ''];
                const cell = el('span', `brief-value ${kind || ''}`, text);
                if (title) cell.title = title;
                grid.append(cell);
            });
        });
        duo.append(grid);
        const sections = cars.length ? [race, duo] : [race];

        brief.replaceChildren(...sections);
        fitNames(brief);
        // it all shows at once: when a race has more to say than fits (a wet NASCAR race has the most
        // rows), the rows close up, and then the type goes down a size
        brief.classList.remove('is-tight', 'is-tighter');
        if (brief.scrollHeight > brief.clientHeight + 1) brief.classList.add('is-tight');
        if (brief.scrollHeight > brief.clientHeight + 1) brief.classList.add('is-tighter');
    }

    // ---- Race trace ----
    // The race history graph from a pit wall: every car measured against one steady pace
    // (the leader's average lap so far), lap by lap. Higher is further ahead, so the lines
    // read top to bottom in race order; a pit stop is a sharp dip, the line climbs back
    // through the stint, and a crash pulls the field together. It flips with the timing
    // tower in the center card. The laps come from /api/race/trace as the race runs.

    const centerBody = document.querySelector('.center-body');
    const tracePanel = document.getElementById('trace-panel');
    const traceCanvas = document.getElementById('trace-canvas');
    const traceContext = traceCanvas.getContext('2d');
    const traceReadout = document.getElementById('trace-readout');
    const centerButtons = [...document.querySelectorAll('.center-views .mini-option')];
    const trace = { laps: [], lastLap: -1, loading: false, hoverLap: null, hoverY: null, width: 0, height: 0 };
    let centerView = localStorage.getItem('centerView') === 'trace' ? 'trace' : 'timing';

    function showCenterView(view) {
        centerView = view;
        localStorage.setItem('centerView', view);
        centerButtons.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.view === view)));
        centerBody.classList.toggle('is-trace', view === 'trace');
        tracePanel.hidden = view !== 'trace';
        if (view === 'trace') {
            sizeTrace();
            loadTrace();
        }
    }

    centerButtons.forEach(button => button.addEventListener('click', () => showCenterView(button.dataset.view)));

    async function loadTrace() {
        if (trace.loading) {
            return;
        }
        // A new race: start over
        if (raceData && raceData.lap - 1 < trace.lastLap) {
            trace.laps = [];
            trace.lastLap = -1;
        }
        trace.loading = true;
        try {
            const data = await getJSON(`/api/race/trace?since=${trace.lastLap}`);
            data.laps.forEach(entry => {
                if (entry.lap > trace.lastLap) {
                    trace.laps.push(entry);
                    trace.lastLap = entry.lap;
                }
            });
        } catch (error) {
            console.error('Race trace did not load:', error);
        } finally {
            trace.loading = false;
        }
        drawTrace();
    }

    function sizeTrace() {
        const ratio = window.devicePixelRatio || 1;
        trace.width = tracePanel.clientWidth;
        trace.height = tracePanel.clientHeight;
        traceCanvas.width = Math.round(trace.width * ratio);
        traceCanvas.height = Math.round(trace.height * ratio);
        traceContext.setTransform(ratio, 0, 0, ratio, 0, 0);
    }

    new ResizeObserver(() => {
        if (centerView === 'trace') {
            sizeTrace();
            drawTrace();
        }
    }).observe(tracePanel);

    // A round step for the gridlines, so there are about `count` of them
    function niceStep(range, count) {
        const rough = range / count;
        const power = 10 ** Math.floor(Math.log10(rough));
        return [1, 2, 5, 10].map(m => m * power).find(step => step >= rough) || power * 10;
    }

    function drawTrace() {
        const ctx = traceContext;
        const { width, height } = trace;
        ctx.clearRect(0, 0, width, height);
        if (!trace.laps.length || !raceData || !width) {
            return;
        }
        const cars = raceData.cars;
        const last = trace.laps[trace.laps.length - 1];
        const latest = last.gaps;
        const plot = { left: 48, right: width - 118, top: 26, bottom: height - 24 };

        // Each car against the leader's average lap so far: seconds ahead (up) or behind (down)
        const pace = last.lap > 0 ? last.leader / last.lap : 0;
        const deltaOf = (entry, number) => entry.lap * pace - (entry.leader + entry.gaps[number]);
        const xOf = lap => plot.left + (lap / lapMax) * (plot.right - plot.left);
        const lapMax = Math.max(20, trace.lastLap);

        // Safety car periods, from race control: shaded, and left out of the scale
        const events = raceData.events || [];
        let outSince = null;
        const bands = [];
        events.filter(event => event.kind === 'control').forEach(event => {
            if (event.code === 'sc_out') outSince = event.lap;
            if (event.code === 'green' && outSince !== null) { bands.push([outSince, event.lap]); outSince = null; }
        });
        if (outSince !== null) bands.push([outSince, trace.lastLap]);
        const neutral = lap => bands.some(([from, to]) => lap >= from && lap <= to);

        // The scale fits the players and most of the field on green laps, so a car that crashed
        // or fell a lap behind, a pit stop's dip or the field bunched behind the safety car
        // doesn't squash everyone else (a line past the edge runs along it)
        const green = trace.laps.filter(entry => !neutral(entry.lap));
        const deltas = [];
        green.forEach(entry => Object.keys(entry.gaps).forEach(number => deltas.push(deltaOf(entry, number))));
        deltas.sort((a, b) => a - b);
        const playerDeltas = green.flatMap(entry => cars.filter(isPlayer).map(car => deltaOf(entry, car.number))).sort((a, b) => a - b);
        const at = (list, share) => (list.length ? list[Math.min(list.length - 1, Math.floor(list.length * share))] : 0);
        let top = Math.max(2, at(deltas, 0.98), at(playerDeltas, 1));
        let bottom = Math.min(-2, at(deltas, 0.04), at(playerDeltas, 0.08));
        const pad = (top - bottom) * 0.06;
        top += pad;
        bottom -= pad;
        const yOf = delta => plot.top + ((top - Math.max(bottom, Math.min(top, delta))) / (top - bottom)) * (plot.bottom - plot.top);

        // Grid: seconds up and down the side, laps along the bottom
        ctx.font = `400 11px ${mapFont}`;
        ctx.lineWidth = 1;
        const secondStep = niceStep(top - bottom, 6);
        ctx.textAlign = 'right';
        ctx.textBaseline = 'middle';
        for (let delta = Math.ceil(bottom / secondStep) * secondStep; delta <= top; delta += secondStep) {
            const y = Math.round(yOf(delta)) + 0.5;
            ctx.strokeStyle = delta === 0 ? 'rgba(255, 255, 255, 0.22)' : 'rgba(255, 255, 255, 0.07)';
            ctx.beginPath();
            ctx.moveTo(plot.left, y);
            ctx.lineTo(plot.right, y);
            ctx.stroke();
            ctx.fillStyle = 'rgba(235, 235, 245, 0.7)';
            ctx.fillText(delta === 0 ? 'Pace' : `${delta > 0 ? '+' : '−'}${Math.abs(delta)} s`, plot.left - 8, y);
        }
        const lapStep = niceStep(lapMax, 8);
        ctx.textAlign = 'center';
        ctx.textBaseline = 'top';
        for (let lap = 0; lap <= lapMax; lap += lapStep) {
            const x = Math.round(xOf(lap)) + 0.5;
            ctx.strokeStyle = 'rgba(255, 255, 255, 0.05)';
            ctx.beginPath();
            ctx.moveTo(x, plot.top);
            ctx.lineTo(x, plot.bottom);
            ctx.stroke();
            ctx.fillStyle = 'rgba(235, 235, 245, 0.7)';
            ctx.fillText(`L${lap}`, x, plot.bottom + 7);
        }

        // Safety car periods: an amber band (a flag's colour); crashes: an amber line where it came out
        ctx.fillStyle = 'rgba(255, 214, 10, 0.08)';
        bands.forEach(([from, to]) => ctx.fillRect(xOf(from), plot.top, Math.max(2, xOf(to) - xOf(from)), plot.bottom - plot.top));
        ctx.save();
        ctx.setLineDash([3, 4]);
        ctx.strokeStyle = 'rgba(255, 214, 10, 0.45)';
        events.filter(event => event.kind === 'crash').forEach(event => {
            const x = Math.round(xOf(event.lap)) + 0.5;
            ctx.beginPath();
            ctx.moveTo(x, plot.top - 6);
            ctx.lineTo(x, plot.bottom);
            ctx.stroke();
        });
        ctx.restore();

        // The line under the pointer (or the arrow keys): the car nearest it on that lap
        const entryAt = new Map(trace.laps.map(entry => [entry.lap, entry]));
        const hoverEntry = trace.hoverLap !== null ? entryAt.get(trace.hoverLap) : null;
        let picked = null;
        if (hoverEntry) {
            const aim = trace.hoverY ?? yOf(0);
            picked = cars.filter(car => hoverEntry.gaps[car.number] !== undefined)
                .reduce((best, car) => {
                    const distance = Math.abs(yOf(deltaOf(hoverEntry, car.number)) - aim);
                    return !best || distance < best.distance ? { car, distance } : best;
                }, null)?.car || null;
        }

        // One line per car: the field thin and grey, the players in their colours, the picked
        // one brighter and thicker
        const colorOf = car => isPlayer(car) ? mapColors[car.ai_or_player] : '#fff';
        ctx.save();
        ctx.beginPath();
        ctx.rect(plot.left, plot.top - 4, plot.right - plot.left + 2, plot.bottom - plot.top + 8);
        ctx.clip();
        ctx.lineJoin = 'round';
        ctx.lineCap = 'round';
        const ordered = [...cars].sort((a, b) => (isPlayer(a) ? 1 : 0) - (isPlayer(b) ? 1 : 0));
        ordered.forEach(car => {
            const player = isPlayer(car);
            ctx.beginPath();
            trace.laps.forEach((entry, i) => {
                if (entry.gaps[car.number] === undefined) return;
                const [x, y] = [xOf(entry.lap), yOf(deltaOf(entry, car.number))];
                if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
            });
            const lit = picked && picked.number === car.number;
            ctx.strokeStyle = colorOf(car);
            ctx.globalAlpha = player || lit ? 1 : 0.25;
            ctx.lineWidth = lit ? 2.5 : player ? 2 : 1.5;
            ctx.stroke();
        });
        if (picked && !isPlayer(picked)) {         // drawn again on top, so it isn't under the others
            ctx.beginPath();
            trace.laps.forEach((entry, i) => {
                if (entry.gaps[picked.number] === undefined) return;
                const [x, y] = [xOf(entry.lap), yOf(deltaOf(entry, picked.number))];
                if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
            });
            ctx.strokeStyle = '#fff';
            ctx.globalAlpha = 1;
            ctx.lineWidth = 2.5;
            ctx.stroke();
        }
        ctx.globalAlpha = 1;

        // The players' pit stops, as dots on their lines
        events.filter(event => (event.kind === 'pit' || (event.kind === 'penalty' && !event.compound)) && event.player).forEach(event => {
            const car = cars.find(c => c.number === event.car);
            const entry = entryAt.get(event.lap);
            if (!car || !entry || entry.gaps[car.number] === undefined) return;
            ctx.beginPath();
            ctx.arc(xOf(event.lap), yOf(deltaOf(entry, car.number)), 4, 0, Math.PI * 2);
            ctx.fillStyle = '#fff';
            ctx.fill();
            ctx.lineWidth = 2;
            ctx.strokeStyle = colorOf(car);
            ctx.stroke();
        });
        ctx.restore();

        // Where each player is now, at the end of their line
        const placeOf = new Map(Object.entries(latest).sort((a, b) => a[1] - b[1]).map(([number], i) => [Number(number), i + 1]));
        const tags = cars.filter(isPlayer).map(car => ({ car, y: yOf(deltaOf(last, car.number)) })).sort((a, b) => a.y - b.y);
        if (tags.length === 2 && tags[1].y - tags[0].y < 22) {
            const middle = (tags[0].y + tags[1].y) / 2;
            tags[0].y = middle - 11;
            tags[1].y = middle + 11;
        }
        ctx.font = `600 11px ${mapFont}`;
        ctx.textAlign = 'left';
        ctx.textBaseline = 'middle';
        tags.forEach(({ car, y }) => {
            const gap = latest[car.number] || 0;
            const text = `#${car.number} P${placeOf.get(car.number)} ${gap === 0 ? 'Leader' : `+${gap.toFixed(1)}`}`;
            const w = ctx.measureText(text).width + 14;
            ctx.beginPath();
            ctx.roundRect(plot.right + 10, y - 10, w, 20, 10);
            ctx.fillStyle = colorOf(car);
            ctx.fill();
            ctx.fillStyle = '#fff';
            ctx.fillText(text, plot.right + 17, y + 0.5);
        });

        // The lap under the pointer: a rule across the plot, the picked car's value, then the players'
        if (hoverEntry) {
            const x = Math.round(xOf(trace.hoverLap)) + 0.5;
            ctx.strokeStyle = 'rgba(255, 255, 255, 0.35)';
            ctx.beginPath();
            ctx.moveTo(x, plot.top);
            ctx.lineTo(x, plot.bottom);
            ctx.stroke();
            const gapsThen = hoverEntry.gaps;
            const order = Object.entries(gapsThen).sort((a, b) => a[1] - b[1]).map(([number]) => Number(number));
            const said = car => {
                const delta = deltaOf(hoverEntry, car.number);
                return `${surname(car.name)} P${order.indexOf(car.number) + 1}, ${gapsThen[car.number] === 0 ? 'leading' : `+${gapText(gapsThen[car.number])} s to the leader`}`
                    + ` (${delta >= 0 ? '+' : '−'}${Math.abs(delta).toFixed(1)} s on pace)`;
            };
            const shown = [picked, ...cars.filter(isPlayer).sort((a, b) => a.ai_or_player - b.ai_or_player)]
                .filter((car, i, list) => car && list.findIndex(other => other && other.number === car.number) === i);
            traceReadout.textContent = `Lap ${trace.hoverLap}${neutral(trace.hoverLap) ? ' · safety car' : ''} · ` + shown.map(said).join(' · ');
        } else {
            traceReadout.textContent = '';
        }
    }

    traceCanvas.addEventListener('pointermove', event => {
        const box = traceCanvas.getBoundingClientRect();
        const left = 48, right = box.width - 118;
        const lapMax = Math.max(20, trace.lastLap);
        const lap = Math.round(((event.clientX - box.left - left) / (right - left)) * lapMax);
        trace.hoverLap = lap >= 0 && lap <= trace.lastLap ? lap : null;
        trace.hoverY = event.clientY - box.top;
        drawTrace();
    });
    traceCanvas.addEventListener('pointerleave', () => {
        trace.hoverLap = null;
        trace.hoverY = null;
        drawTrace();
    });
    // The arrow keys walk along the laps (the picked line is the nearest the middle, or the last one picked)
    traceCanvas.tabIndex = 0;
    traceCanvas.addEventListener('keydown', event => {
        if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
        const step = event.key === 'ArrowRight' ? 1 : -1;
        trace.hoverLap = Math.max(0, Math.min(trace.lastLap, (trace.hoverLap ?? trace.lastLap) + step));
        drawTrace();
        event.preventDefault();
    });
    traceCanvas.addEventListener('blur', () => {
        trace.hoverLap = null;
        drawTrace();
    });

    showCenterView(centerView);

    // ---- Server calls ----

    // The feed and race control's log only grow, so each refresh asks for what's new since the
    // copy kept here, and puts the two together (the server sends all of it for another race)
    const copy = { race: null, feed: [], events: [] };
    async function fetchRace() {
        const data = await getJSON(`/api/race?race=${copy.race ?? -1}&feed_from=${copy.feed.length}&events_from=${copy.events.length}`);
        if (data.race_serial !== undefined) {
            const same = data.race_serial === copy.race;
            copy.feed = same && data.feed_from === copy.feed.length ? copy.feed.concat(data.feed) : data.feed_from === 0 ? data.feed : null;
            copy.events = same && data.events_from === copy.events.length ? copy.events.concat(data.events) : data.events_from === 0 ? data.events : null;
            copy.race = data.race_serial;
            if (!copy.feed || !copy.events) {            // out of step: start again from the whole race
                copy.race = null;
                copy.feed = [];
                copy.events = [];
                return fetchRace();
            }
            data.feed = copy.feed;
            data.events = copy.events;
        }
        return data;
    }

    async function refresh() {
        try {
            const data = await fetchRace();
            raceData = data;
            if (data.finished && !lookingBack) {
                stopAutoPlay();
                window.location.href = '/end';
            } else {
                viewing = null;              // anything that changes the race brings the page back to now
                if (data.finished) showFinished();
                render(data);
                showViewing();
            }
        } catch (error) {
            console.error('Error fetching race data:', error);
        }
    }

    // Runs one lap, or several at once; the server never runs past the final lap
    async function advanceLap(laps = 1) {
        if (lapInFlight) {
            return;
        }
        lapInFlight = true;
        hidePause();
        try {
            await postJSON('/api/race/lap', { laps });
            pittedThisLap.clear();
            feedAlert = '';
            await refresh();
            await autoPitDue();
        } catch (error) {
            console.error('Error advancing lap:', error);
        } finally {
            lapInFlight = false;
        }
    }

    async function pit(card) {
        const name = card.car ? card.car.name : `Car #${card.number}`;
        if (pittedThisLap.has(card.number)) {
            showFeedAlert(`${name} already pitted this lap`);
            return;
        }
        pittedThisLap.add(card.number);
        feedAlert = '';
        hidePause();
        try {
            await postJSON('/api/race/pit', { number: card.number });
            await refresh();
        } catch (error) {
            console.error(`Error pitting car #${card.number}:`, error);
        }
    }

    async function setStrategy(card, level) {
        try {
            if (card.car && card.car.auto_strategy) await setAutoStrategy(card, false);   // a level picked by hand turns Auto off
            await postJSON('/api/race/strategy', { number: card.number, push_level: Number(level) });
            await refresh();
        } catch (error) {
            console.error(`Error updating strategy for car #${card.number}:`, error);
        }
    }

    // ---- Auto-play ----
    // Runs laps on a timer. When a player car runs low on tires or fuel it either
    // pits by itself (Auto-pit on) or pauses with a prompt to pit and carry on.

    let autoPlaying = false;
    let autoPlayTimer = null;
    let pendingLow = [];
    const pauseToast = document.getElementById('pause-toast');

    // Each car has its own Auto-pit and Auto-strategy switch, kept in the browser by player slot
    // (the old one-for-both setting is where a slot starts)
    const kept = (key, slot) => (localStorage.getItem(`${key}${slot}`) ?? localStorage.getItem(key)) === 'true';
    const autoPitBySlot = { 1: kept('autoPit', 1), 2: kept('autoPit', 2) };
    const autoStrategyBySlot = { 1: kept('autoStrategy', 1), 2: kept('autoStrategy', 2) };

    // The server holds auto-strategy per car; bring each car in line with its switch
    async function syncAutoStrategy() {
        let changed = false;
        for (const card of playerCards) {
            if (card.car && Boolean(card.car.auto_strategy) !== autoStrategyBySlot[card.slot]) {
                await postJSON('/api/race/auto_strategy', { enabled: autoStrategyBySlot[card.slot], number: card.number });
                changed = true;
            }
        }
        if (changed) await refresh();
    }

    // The dock's two switches, for both cars: on while either car has it on
    const dockStrategy = document.getElementById('dock-autostrategy');
    const dockPit = document.getElementById('dock-autopit');
    function showDockSwitches() {
        setSwitch(document.getElementById('dock-autostrategy'),
            playerCards.some(card => (card.car ? Boolean(card.car.auto_strategy) : autoStrategyBySlot[card.slot])));
        setSwitch(document.getElementById('dock-autopit'), playerCards.some(card => autoPitBySlot[card.slot]));
    }

    async function setAutoStrategy(card, enabled) {
        autoStrategyBySlot[card.slot] = enabled;
        localStorage.setItem(`autoStrategy${card.slot}`, String(enabled));
        setSwitch(card.autoStrategySwitch, enabled);
        await postJSON('/api/race/auto_strategy', { enabled, number: card.number });
    }

    function startAutoPlay() {
        hidePause();
        autoPlaying = true;
        autoPlayButton.setAttribute('aria-pressed', 'true');
        autoPlayButton.replaceChildren(icon('pause.fill'));
        autoPlayButton.setAttribute('aria-label', 'Pause');
        autoPlayButton.title = 'Pause';
        document.body.classList.add('racing');
        autoPlayStep();
    }

    function stopAutoPlay() {
        autoPlaying = false;
        clearTimeout(autoPlayTimer);
        autoPlayButton.setAttribute('aria-pressed', 'false');
        autoPlayButton.replaceChildren(icon('play.fill'));
        autoPlayButton.setAttribute('aria-label', 'Auto Play');
        autoPlayButton.title = 'Auto Play';
        document.body.classList.remove('racing');
        raceMotion.halt();
    }

    async function autoPlayStep() {
        if (!autoPlaying) {
            return;
        }
        await advanceLap(1);
        if (!autoPlaying) {
            return;
        }
        const low = lowCars();
        const waiting = low.filter(item => !autoPitOn(item.card));
        if (waiting.length) {
            stopAutoPlay();
            showPause(waiting);
            return;
        }
        autoPlayTimer = setTimeout(autoPlayStep, AUTO_PLAY_DELAY_MS);
    }

    // Player cars that just ran low, once per stint. A car that can reach the
    // flag on what it has left doesn't count.
    function lowCars() {
        const lapsToGo = raceData ? raceData.lap_count - raceData.lap + 1 : Infinity;
        const low = [];
        playerCards.forEach(card => {
            const car = card.car;
            if (!car || car.out) {
                return;
            }
            const refuel = !(raceData && raceData.rules && raceData.rules.refuel === false);
            const canFinish = Math.min(car.tire_laps, refuel ? car.fuel_laps : Infinity) >= lapsToGo;
            [['tire', car.tire_life, LOW_TIRE, 'tires'], ...(refuel ? [['fuel', car.fuel_level, LOW_FUEL, 'fuel']] : [])]
                .forEach(([kind, value, limit, label]) => {
                    const key = `${car.number}-${kind}`;
                    if (value > limit) {
                        warned.delete(key);
                    } else if (!warned.has(key) && !canFinish) {
                        warned.add(key);
                        low.push({ card, text: `${car.name}'s ${label} at ${value.toFixed(0)}%` });
                    }
                });
        });
        return low;
    }

    // Auto-pit: a car with it on stops on its planned lap (its window's ideal lap), or as soon as
    // it runs low, whichever comes first, after any lap however it was run
    async function autoPitDue() {
        if (!raceData || raceData.finished) return;
        const run = raceData.lap - 1;
        const low = new Set(lowCars().map(item => item.card));
        // ... or when the weather has turned and it's on the wrong kind of tire (with more than three laps left)
        const due = playerCards.filter(card => autoPitOn(card) && card.car && !card.car.out
            && (low.has(card) || (card.car.pit_window && card.car.pit_window.stops && card.car.pit_window.ideal <= run)
                || (card.car.wrong_tires && raceData.lap_count - run > 3)));
        if (due.length) await pitCars(due.map(card => ({ card })));
    }

    async function pitCars(low) {
        const cards = [...new Set(low.map(item => item.card))];
        for (const card of cards) {
            if (!pittedThisLap.has(card.number)) {
                pittedThisLap.add(card.number);
                await postJSON('/api/race/pit', { number: card.number });
            }
        }
        await refresh();
    }

    function showPause(low) {
        pendingLow = low;
        document.getElementById('pause-text').textContent = low.map(item => item.text).join(' · ');
        pauseToast.hidden = false;
        document.getElementById('toast-pit-button').focus({ preventScroll: true });
    }

    function hidePause() {
        pauseToast.hidden = true;
    }

    // Any manual lap control takes over from auto-play
    function manual(action) {
        return () => {
            stopAutoPlay();
            action();
        };
    }

    // ---- Looking back: the pit wall as the race ended, opened from the finished screen
    // (/home?review). It stays on the last lap; the race's controls step aside for the way back. ----
    function showFinished() {
        if (document.body.classList.contains('is-looking-back')) return;
        document.body.classList.add('is-looking-back');
        stopAutoPlay();
        // the race's own controls step aside (the lap arrows stay): Results and New Race take the primary place
        document.querySelectorAll('#autoplay-button, .dock-auto .btn, #lap-button').forEach(button => { button.hidden = true; });
        document.querySelector('.lap-controls')?.classList.add('is-after');
        const back = document.getElementById('results-button');
        if (back) back.hidden = false;
        const next = document.getElementById('dock-new-race');
        if (next) next.hidden = false;
        document.querySelectorAll('#panel-play button, #panel-play input, #lapx10-button, #skip-button')
            .forEach(control => { control.disabled = true; });

    }
    document.getElementById('results-button')?.addEventListener('click', () => { window.location.href = '/end'; });
    document.getElementById('dock-new-race')?.addEventListener('click', resetAndGoToSetup);

    // ---- Going back through the laps: ‹ and › step a lap at a time, from the grid to now. While
    // an earlier lap is on screen the badge says Replay; › past the last one is the race now. ----
    const prevButton = document.getElementById('nav-prev-button');
    const nextButton = document.getElementById('nav-next-button');
    function showViewing() {
        const kept = raceData && raceData.laps_kept;
        const shown = viewing ?? (raceData ? raceData.lap : 0);
        prevButton.disabled = !kept || shown <= kept[0];
        nextButton.disabled = viewing === null;
        const live = document.querySelector('.map-card .live');
        if (live) {
            const word = viewing !== null ? 'Replay' : raceData && raceData.finished ? 'Final' : 'Live';
            live.classList.toggle('is-final', word !== 'Live');
            live.lastChild.textContent = word;
        }
    }
    async function showLap(lap) {
        const kept = raceData && raceData.laps_kept;
        if (!kept || lap < kept[0]) return;
        if (lap >= raceData.lap) {           // caught up: the race now
            viewing = null;
            render(raceData);
            showViewing();
            return;
        }
        try {
            const data = await getJSON(`/api/race?lap=${lap}`);
            if (data.error) return;
            viewing = lap;
            render(data);
            showViewing();
        } catch (error) {
            console.error(`Couldn't show lap ${lap}:`, error);
        }
    }
    prevButton.addEventListener('click', () => {
        stopAutoPlay();                      // Auto Play would only bring it straight back
        showLap((viewing ?? raceData.lap) - 1);
    });
    nextButton.addEventListener('click', () => {
        if (viewing !== null) showLap(viewing + 1);
    });

    // ---- Other controls ----

    function skipToFinalLap() {
        if (raceData && raceData.lap < raceData.lap_count) {
            advanceLap(raceData.lap_count - raceData.lap);
        }
    }

    // ---- Wire up ----

    autoPlayButton.addEventListener('click', () => (autoPlaying ? stopAutoPlay() : startAutoPlay()));
    // the dock's switches turn both cars' on or off together (a car that's out stays as it was)
    if (dockStrategy) {
        dockStrategy.addEventListener('click', async () => {
            const on = dockStrategy.getAttribute('aria-checked') !== 'true';
            for (const card of playerCards) {
                if (!(card.car && card.car.out)) await setAutoStrategy(card, on);
            }
            showDockSwitches();
            await refresh();
        });
    }
    if (dockPit) {
        dockPit.addEventListener('click', async () => {
            const on = dockPit.getAttribute('aria-checked') !== 'true';
            playerCards.forEach(card => {
                autoPitBySlot[card.slot] = on;
                localStorage.setItem(`autoPit${card.slot}`, String(on));
            });
            showDockSwitches();
            if (raceData) renderPlayerCards(raceData.cars);
            await autoPitDue();
        });
    }
    showDockSwitches();
    playerCards.forEach(card => {
        if (card.autoStrategySwitch) {
            card.autoStrategySwitch.addEventListener('click', async () => {
                await setAutoStrategy(card, !autoStrategyBySlot[card.slot]);
                await refresh();
            });
        }
        if (card.autoPitSwitch) {
            card.autoPitSwitch.addEventListener('click', async () => {
                autoPitBySlot[card.slot] = !autoPitBySlot[card.slot];
                localStorage.setItem(`autoPit${card.slot}`, String(autoPitBySlot[card.slot]));
                setSwitch(card.autoPitSwitch, autoPitBySlot[card.slot]);
                if (raceData) renderPlayerCards(raceData.cars);
                await autoPitDue();
            });
        }
    });
    document.getElementById('toast-pit-button').addEventListener('click', async () => {
        hidePause();
        await pitCars(pendingLow);
        startAutoPlay();
    });
    document.getElementById('toast-continue-button').addEventListener('click', startAutoPlay);
    document.getElementById('lap-button').addEventListener('click', manual(() => advanceLap(1)));
    document.getElementById('lapx10-button').addEventListener('click', manual(() => advanceLap(10)));
    document.getElementById('skip-button').addEventListener('click', manual(skipToFinalLap));
    document.getElementById('reset-button').addEventListener('click', manual(resetAndGoToSetup));

    playerCards.forEach((card, i) => {
        const image = localStorage.getItem(`player${i + 1}Picture`) || PROFILE_IMAGES[i];
        card.avatar.style.backgroundImage = profileUrl(image);
        if (card.nameBox) card.nameBox.dataset.picture = image;
        card.pitButton.addEventListener('click', () => pit(card));
        card.radios.forEach(radio => radio.addEventListener('change', () => setStrategy(card, radio.value)));
        if (card.compoundSwitch) {
            card.compoundSwitch.querySelectorAll('.mini-option').forEach(button => button.addEventListener('click', async () => {
                try {
                    await postJSON('/api/race/tires', { number: card.number, compound: button.dataset.compound || null });
                    await refresh();
                } catch (error) {
                    console.error(`Error picking tires for car #${card.number}:`, error);
                }
            }));
        }
    });

    measurePanels();
    if (document.fonts) {
        document.fonts.ready.then(measurePanels);
    }
    showSide(localStorage.getItem('leftTab'));
    const savedTab = localStorage.getItem('rightTab');
    if (savedTab && savedTab !== 'play' && document.getElementById(`panel-${savedTab}`)) {
        showTab(savedTab);
    }
    refresh().then(syncAutoStrategy);
}

// ---------------------------------------------------------------------------
// Results page (end.html)
// ---------------------------------------------------------------------------

function initializeEndPage() {
    const fillStandings = createStandings(document.getElementById('end-standings-table-body'), [
        COLUMNS.position, COLUMNS.car, COLUMNS.driver, COLUMNS.gap, COLUMNS.interval, COLUMNS.best, COLUMNS.stops
    ]);     // (the race time: the winner's is on the podium, everyone else's is it plus their gap)

    document.getElementById('reset-button-2').addEventListener('click', resetAndGoToSetup);
    document.getElementById('pitwall-button')?.addEventListener('click', () => { window.location.href = '/home?review'; });

    // A driver's card opens in the finished card itself, in place of the board and at its size (as
    // it does in the lap panel on the pit wall): the celebration carries on behind, and back (or
    // Escape) returns to the tab it was opened from
    const endCard = document.querySelector('.end-card');
    const endDetail = document.getElementById('end-driver-detail');
    function closeEndDetail() {
        if (!endCard.classList.contains('shows-detail')) return;
        endDetail.hidden = true;
        endDetail.replaceChildren();
        endCard.classList.remove('shows-detail');
        endCard.style.height = '';
    }
    if (endCard && endDetail) {
        openDriverInPlace = (name, extra) => {
            const tab = document.querySelector('.end-switch .mini-option[aria-pressed="true"]');
            if (!endCard.classList.contains('shows-detail')) endCard.style.height = `${endCard.offsetHeight}px`;     // the card keeps its size
            fetchDriverCard(name, extra).then(card => {
                if (!card) return;
                endCard.classList.add('shows-detail');
                endDetail.classList.remove('is-turning');
                void endDetail.offsetWidth;
                endDetail.classList.add('is-turning');
                fillDriverDetail(endDetail, card, extra, tab ? tab.textContent.trim() : 'Results', closeEndDetail);
            });
            return true;
        };
        document.addEventListener('keydown', event => { if (event.key === 'Escape') closeEndDetail(); });
    }

    // The podium's pictures: a player keeps the one they chose; a driver shows their own photo,
    // the one on their card (their initials until it comes, or if they have none)
    const pictureFor = car => localStorage.getItem(`player${car.ai_or_player}Picture`) || PROFILE_IMAGES[car.ai_or_player - 1];
    function podiumPhoto(avatar, car) {
        if (isPlayer(car)) {
            avatar.style.backgroundImage = profileUrl(pictureFor(car));
            return;
        }
        avatar.classList.add('is-initials');
        avatar.textContent = initialsOf(car.name);
        fetchDriverCard(car.name).then(card => {
            if (!card || !card.portrait) return;
            avatar.classList.remove('is-initials');
            avatar.textContent = '';
            avatar.style.backgroundImage = `url("${card.portrait.url}")`;
            avatar.style.backgroundPosition = card.portrait.focus || '50% 25%';
        });
    }

    // ---- Highlights: one story at a time under the podium, turning over every few seconds; a click
    // shows the next, the pointer on it holds it, and the dots say where in the reel it is ----
    function showHighlights(stories, cars) {
        const box = document.getElementById('highlights');
        if (!box || !stories.length) return;
        const by = document.getElementById('highlights-by');
        const role = document.getElementById('highlights-role');
        const title = document.getElementById('highlights-title');
        const text = document.getElementById('highlights-text');
        const bar = document.getElementById('highlights-bar');
        const SYMBOLS = { report: 'doc.text', stats: 'chart.xyaxis.line', reaction: 'bubble.left', radio: 'antenna.radiowaves.left.and.right',
                          press: 'mic', team: 'wrench.and.screwdriver' };
        let index = 0;
        const show = next => {
            index = (next + stories.length) % stories.length;
            const story = stories[index];
            const kind = story.kind || 'report';
            const car = story.number !== undefined ? cars.find(other => other.number === story.number) : null;
            box.dataset.kind = kind;
            box.className = `highlights${story.slot ? ` player-${story.slot}` : ''}`;
            void box.offsetWidth;                       // start the fade, and the line, again
            box.classList.add('is-turning');
            // who is speaking: a driver's own picture (a player's team has the player's), or the
            // symbol of what it is (a report, a reaction). A fresh one each time, so a picture that
            // comes late never lands on the next story.
            const avatar = el('span', 'highlights-avatar');
            if (car) podiumPhoto(avatar, car);
            else avatar.append(icon(SYMBOLS[kind] || 'doc.text'));
            document.getElementById('highlights-avatar').replaceWith(avatar);
            avatar.id = 'highlights-avatar';
            by.replaceChildren(story.by || '');
            if (kind === 'reaction') by.append(icon('checkmark.seal.fill', 'feed-tick'));
            role.textContent = kind === 'reaction' ? story.handle || '' : story.role || '';
            title.textContent = story.title || '';
            title.hidden = !story.title;
            const quoted = kind === 'press' || kind === 'reaction' || kind === 'radio';
            text.textContent = quoted ? `“${story.text}”` : story.summary || story.text || '';
            text.classList.toggle('is-quote', quoted);
            // a debrief: under its summary, what worked (green, up) and what cost time (red, down)
            // a debrief shows the first thing that worked and the first that cost time (the Feed's
            // post has them all), so it's no taller than the other posts
            const every = [...(story.worked || []).map(point => ['is-up', 'arrowtriangle.up.fill', point]),
                           ...(story.cost || []).map(point => ['is-down', 'arrowtriangle.down.fill', point])];
            const points = [every.find(([way]) => way === 'is-up'), every.find(([way]) => way === 'is-down')].filter(Boolean);
            if (points.length < 2 && every.length > 1) points.push(every.find(point => !points.includes(point)));
            const list = el('ul', 'highlights-points');
            points.forEach(([way, symbol, point]) => {
                const row = el('li', way);
                row.append(icon(symbol), el('span', '', point.charAt(0).toUpperCase() + point.slice(1)));
                list.append(row);
            });
            list.hidden = !points.length;
            document.getElementById('highlights-points').replaceWith(list);
            list.id = 'highlights-points';
        };
        box.hidden = false;
        // as tall as its tallest post, so the card never changes size as they turn over
        let tallest = 0;
        stories.forEach((story, at) => {
            show(at);
            tallest = Math.max(tallest, box.offsetHeight);
        });
        box.style.minHeight = `${tallest}px`;
        show(0);
        fitResults();
        box.addEventListener('click', () => show(index + 1));
        // the line along the bottom is the clock: when it has run its length the next one shows (it
        // stops while the pointer is on the card, and doesn't run for anyone who asked for less motion)
        bar.addEventListener('animationend', () => show(index + 1));
    }

    // The results fill their side of the card: the rows share the height the podium side has made
    // (never tighter than the timing tower's rows, never so tall they look empty)
    const ROW_HEIGHTS = [30, 40];
    function fitResults() {
        const view = document.getElementById('end-results');
        const table = view && view.querySelector('table');
        const rows = table ? table.querySelectorAll('tbody tr').length : 0;
        if (!rows || !view.clientHeight) return;
        const room = view.clientHeight - table.tHead.offsetHeight - 2;
        table.style.setProperty('--end-row', `${Math.max(ROW_HEIGHTS[0], Math.min(ROW_HEIGHTS[1], Math.floor(room / rows * 10) / 10))}px`);
    }
    if (document.getElementById('end-results')) {
        new ResizeObserver(fitResults).observe(document.getElementById('end-results'));
    }

    // Podium: second, first, third from left to right, like the real thing
    function renderPodium(cars, gapOf) {
        const podium = document.getElementById('podium');
        const spots = [1, 0, 2].filter(index => cars[index]).map(index => {
            const car = cars[index];
            const place = index + 1;
            const spot = linkDriver(el('div', `podium-spot place-${place}${isPlayer(car) ? ` is-player player-${car.ai_or_player}` : ''}`), car);
            spot.style.animationDelay = `${[0.35, 0.15, 0.55][index]}s`;

            const avatar = el('div', 'podium-avatar');
            podiumPhoto(avatar, car);
            const name = el('p', 'podium-name');
            const number = el('p', 'podium-car', `#${car.number}${isPlayer(car) ? ' · You' : ''}`);
            const time = el('p', 'podium-time', place === 1 ? raceText(car.total_race_time) : `+${gapText(gapOf(car))}`);
            const block = el('div', 'podium-block');
            block.append(el('span', 'podium-place', place));

            spot.append(avatar, name, number, time, block);
            setTimeout(() => setMarquee(name, car.name), 0);
            return spot;
        });
        podium.replaceChildren(...spots);
    }

    getJSON('/api/race')
        .then(data => {
            setUnits(data.mode, data.track);        // the finished card in the race's units, as the pit wall was
            if (data.track) {
                backdrop.setTrack(data.track);
                backdrop.setPace(0.35);
                const leaderTime = data.cars.length ? data.cars[0].total_race_time : 0;
                backdrop.setScene(((data.track.start_time + leaderTime / 60) / 60) % 24, data.track.weather.condition);
            }
            // the places each car made up or lost from the grid, as arrows by its place
            const deltas = new Map(data.cars.map((car, index) => [car.number, car.grid ? car.grid - (index + 1) : 0]));
            const context = { ...timingContext(data.cars), fastest: data.fastest_lap, finished: data.finished, deltas };
            fillStandings(data.cars, context);
            renderPodium(data.cars, context.gapOf);

            // The race's ticket stub, under the podium: the circuit (its outline, name and place), then the
            // laps, the weather at the flag and the winner's race time
            const ticket = document.getElementById('race-ticket');
            if (ticket && data.track && data.cars.length) {
                const track = data.track;
                const main = el('div', 'ticket-main');
                const place = el('div', 'ticket-place');
                // the event's title where the race has one (a long one scrolls), then which running it was and where
                const event = track.event;
                const name = el('p', 'ticket-name');
                const where = el('p', 'ticket-where');
                place.append(name, where);
                const map = document.createElementNS(SVG, 'svg');
                map.setAttribute('class', 'ticket-map');
                map.setAttribute('aria-hidden', 'true');
                const line = document.createElementNS(SVG, 'path');
                line.setAttribute('d', track.outline || '');
                map.append(line);
                main.append(map, place);
                const cell = (label, ...value) => {
                    const box = el('div', 'ticket-cell');
                    const figure = el('p', 'ticket-value');
                    figure.append(...value);
                    box.append(el('p', 'ticket-label', label), figure);
                    return box;
                };
                const stub = el('div', 'ticket-stub');
                const hour = ((track.start_time + data.cars[0].total_race_time / 60) / 60) % 24;
                const weather = track.weather || {};
                const sky = cell(weather.condition || 'Weather', icon(weatherSymbol(weather.condition, hour < 6 || hour >= 20)), airText(weather.temperature));
                sky.title = `${weather.condition}, track ${String(weather.surface || 'dry').toLowerCase()}`;
                stub.append(cell('Laps', String(data.lap_count)), sky, cell('Race time', raceText(data.cars[0].total_race_time)));
                ticket.replaceChildren(main, stub);
                ticket.title = `${event ? `${event.title}, ` : ''}${track.name}, ${track.location}`;
                ticket.hidden = false;
                // set once the stub is on the page, so a title too long for it is measured and scrolls
                setMarquee(name, event ? event.title : track.short || track.name);
                setMarquee(where, event ? [event.running > 1 ? `${ordinal(event.running)} running` : 'Inaugural', track.short, track.location].filter(Boolean).join(' · ')
                    : [track.location, track.series].filter(Boolean).join(' · '));
                // the outline fills its box, whatever the circuit's shape (measured once it's on the page)
                if (track.outline) {
                    const size = line.getBBox();
                    map.setAttribute('viewBox', `${size.x - 6} ${size.y - 6} ${size.width + 12} ${size.height + 12}`);
                }
            }

            // The race's highlights: its story in order, every one of them a post in the Feed too
            const winner = data.cars[0];
            showHighlights([...(data.highlights || [])], data.cars);

            // Each player's result, in player order: their picture, name, place, and the places made
            // up (green) or lost (red) from the grid; a click opens their card
            document.getElementById('player-finishes').replaceChildren(...data.cars
                .map((car, index) => ({ car, position: index + 1 }))
                .filter(({ car }) => isPlayer(car))
                .sort((a, b) => a.car.ai_or_player - b.car.ai_or_player)
                .map(({ car, position }) => {
                    const chip = linkDriver(el('div', `finish-chip player-${car.ai_or_player}`), car);
                    const photo = el('span', 'finish-photo');
                    podiumPhoto(photo, car);
                    const change = car.grid ? car.grid - position : 0;
                    const delta = el('span', `finish-delta ${change > 0 ? 'is-up' : change < 0 ? 'is-down' : 'is-flat'}`);
                    if (change) delta.append(icon(change > 0 ? 'arrowtriangle.up.fill' : 'arrowtriangle.down.fill'), String(Math.abs(change)));
                    else delta.textContent = '–';
                    const place = el('span', 'finish-place', car.out ? 'Out' : `P${position}`);
                    chip.title = `${car.name}: ${car.out ? `out on lap ${car.out_lap}` : `P${position}`}${car.grid ? `, from P${car.grid} on the grid` : ''}`;
                    chip.append(photo, el('span', 'finish-name', car.name), place, delta);
                    return chip;
                }));

            // Who won, beside "Finished!": "You win" when it was one of the players
            const headline = document.getElementById('end-winner');
            if (winner) {
                const at = data.track ? ` at ${data.track.short}` : '';
                if (isPlayer(winner)) {
                    headline.className = `end-winner player-${winner.ai_or_player}`;
                    setMarquee(headline, [el('b', '', 'You win'), document.createTextNode(`${at}, ${winner.name}!`)]);
                } else {
                    setMarquee(headline, [el('b', '', winner.name), document.createTextNode(` wins${at}`)]);
                }
            }

            renderAftermath(data);
            renderStats(data);
            // the charts: the race's trace first (every car's gap after each lap), drawn when Stats opens
            bento.data = data;
            bento.width = 0;
            getJSON('/api/race/trace').then(trace => {
                bento.laps = trace.laps;
                drawBento();
            }).catch(error => console.error('The race trace did not load:', error));
            raceForExport = data;
            if (data.finished) {
                keepFeedLive();
            }
            getJSON('/api/leaderboard').then(board => renderBoard(board, data)).catch(() => {});
            celebrate();
        })
        .catch(error => console.error('Error fetching race data:', error));

    // ---- After the flag: the race in numbers, then what was said about it ----
    const SVG = 'http://www.w3.org/2000/svg';
    // The finished board's Feed runs on the race clock too: "now" is the newest thing said, so
    // as reactions keep coming in, the rest get older
    let storyTrack = null;
    let storyNow = 0;
    const newest = items => items.reduce((latest, item) => (typeof item.at === 'number' ? Math.max(latest, item.at) : latest), 0);

    function renderAftermath(data) {
        const story = data.aftermath || [];
        storyTrack = data.track || null;
        storyNow = newest(story);
        // (the race in numbers is drawn as charts on the Stats tab: see the bento below)
        // newest first, each reply under the post it answers
        const threads = [];
        story.filter(item => item.kind !== 'stat').forEach(item => {
            if (item.reply_to && threads.length) {
                threads[threads.length - 1].push(item);
            } else {
                threads.push([item]);
            }
        });
        document.getElementById('aftermath').replaceChildren(...threads.reverse().flat().map(storyRow));
        tickAgo(document.getElementById('aftermath'), storyNow);
        fitNames(document.getElementById('aftermath'));
    }

    function storyRow(item) {
        {
            const row = el('li', `feed-item is-${item.kind}${item.reply_to ? ' is-reply' : ''}`);
            const head = el('p', 'feed-head');
            if (item.kind === 'booth') {
                head.append(el('span', 'feed-tag', 'Booth'));
            } else if (item.kind === 'radio') {
                head.append(el('span', 'feed-tag', item.role ? 'Team boss' : 'Radio'));
            } else if (item.kind === 'press') {
                head.append(el('span', 'feed-tag', 'Press conference'));
            } else if (item.kind === 'team') {
                head.append(el('span', 'feed-tag', 'Debrief'));
            }
            head.append(scrollingName('feed-who', item.who));
            if (item.kind === 'social' && item.group !== 'fan') {
                row.dataset.group = item.group;
                head.append(icon('checkmark.seal.fill', 'feed-tick'));
            }
            // one of the race's highlights (the reel under the podium is made of these posts)
            if (item.highlight) {
                row.classList.add('is-highlight');
                const mark = el('span', 'feed-highlight');
                mark.append(icon('sparkles'), 'Highlight');
                mark.title = 'Featured in the Highlights under the podium';
                head.append(mark);
            }
            if (typeof item.at === 'number') {
                const when = el('span', 'feed-lap');
                when.append(agoLabel(item, storyTrack));
                head.append(when);
            }
            row.append(head, el('p', 'feed-text', item.kind === 'radio' || item.kind === 'press' ? `“${item.text}”` : item.text));
            if (item.handle) {
                row.dataset.handle = item.handle;          // for answers to find the post they answer
                const meta = el('p', 'feed-meta');
                meta.append(scrollingName('feed-handle', `@${item.handle}`));
                row.append(meta);
            }
            return row;
        }
    }

    // The feed stays live: every few seconds something more comes in (a post, an answer, the
    // booth winding down), for as long as the page is open and there's anything left to say.
    // It waits while the tab is out of sight. A dot on the Feed tab says there's something new.
    function keepFeedLive() {
        const list = document.getElementById('aftermath');
        const dot = document.getElementById('feed-new');
        if (!list || !dot) {
            return;                // a page from an older server: its feed doesn't go on
        }
        // the newest post by an account: an answer to it goes right under it
        const postBy = handle => [...list.children].find(row => !row.classList.contains('is-reply') && row.dataset.handle === handle);
        async function next() {
            let wait = 3500 + Math.random() * 5500;
            if (!document.hidden) {
                try {
                    const { item } = await postJSON('/api/race/reaction');
                    if (!item) {
                        return;                            // everything has been said
                    }
                    if (raceForExport) {
                        raceForExport.aftermath.push(item);
                    }
                    storyNow = newest([item, { at: storyNow }]);
                    const row = storyRow(item);
                    // under the post that started it (a fight goes on under its first post), else whoever it answers
                    let after = item.reply_to ? postBy(item.thread || item.reply_to) || postBy(item.reply_to)
                        || [...list.children].find(other => other.dataset.handle === item.reply_to) : null;
                    if (after) {
                        // under the post it answers, and under any answers already there
                        while (after.nextElementSibling && after.nextElementSibling.classList.contains('is-reply')) {
                            after = after.nextElementSibling;
                        }
                        after.after(row);
                        wait = 1800 + Math.random() * 2600;   // answers come quicker
                    } else {
                        list.prepend(row);
                    }
                    tickAgo(list, storyNow);
                    fitNames(row);
                    dot.hidden = !document.getElementById('end-story').hidden;
                } catch (error) {
                    wait = 15000;                           // the server is away: try again in a while
                }
            }
            setTimeout(next, wait);
        }
        setTimeout(next, 5000);
    }

    // ---- Stats: every driver's race in figures ----
    function renderStats(data) {
        // the awards: who took what, and what for (a page from an older server has no place for them)
        const awards = document.getElementById('end-awards');
        const awardsHead = document.getElementById('awards-head');
        if (awardsHead) awardsHead.hidden = !(data.awards || []).length;
        if (awards) {
            // a bento of their own, like the board's awards: each in its colour over a wash of it, its
            // symbol by its name, then who took it (their picture) and what for. Driver of the Day is
            // across the top; the rest go two and three to a row.
            const list = data.awards || [];
            const rest = Math.max(0, list.length - 1);
            const halves = rest === 1 ? 0 : [1, 2, 0, 3].find(count => rest - 2 * count >= 0 && (rest - 2 * count) % 3 === 0) || 0;
            awards.replaceChildren(...list.map((award, index) => {
                const [symbol, color] = RACE_AWARDS[award.title] || ['star.fill', '#8e8e93'];
                const size = index === 0 || rest === 1 ? 'hero' : index <= halves * 2 ? 'half' : 'third';
                const car = data.cars.find(other => other.name === award.who);
                const card = el('li', `race-award is-${size}${award.slot ? ` player-${award.slot}` : ''}`);
                card.style.setProperty('--award', color);
                linkDriver(card, car);
                card.title = `${award.title}: ${award.who}, ${award.detail}`;
                const head = el('p', 'race-award-title');
                head.append(icon(symbol), award.title);
                const who = el('div', 'race-award-who');
                const photo = el('span', 'race-award-photo');
                if (car) podiumPhoto(photo, car);
                const text = el('div', 'race-award-text');
                text.append(scrollingName('race-award-name', award.who), el('p', 'race-award-detail', award.detail));
                who.append(photo, text);
                card.append(head, who);
                if (size === 'hero') card.append(icon(symbol, 'race-award-mark'));
                return card;
            }));
        }
        // the table, as the results draw theirs: each place with the places made up from the grid,
        // the car on its team's color, the name, then the race in figures; one column more where the
        // mode has something to show (the compounds run, or the stage points)
        const extra = data.stages ? COLUMNS.stagePoints : data.rules && data.rules.compounds ? COLUMNS.compoundsRun : null;
        const columns = [COLUMNS.position, COLUMNS.car, COLUMNS.driver, COLUMNS.grid, COLUMNS.led, COLUMNS.stops, COLUMNS.best, ...(extra ? [extra] : [])];
        const body = document.getElementById('stats-body');
        const headRow = body.closest('table').querySelector('thead tr');
        headRow.querySelector('.stats-extra')?.remove();
        if (extra) {
            const th = el('th', 'num stats-extra', extra.head);
            th.title = extra.title;
            headRow.append(th);
        }
        body.replaceChildren();
        const deltas = new Map(data.cars.map((car, index) => [car.number, car.grid ? car.grid - (index + 1) : 0]));
        createStandings(body, columns, data.cars.length)(data.cars, { ...timingContext(data.cars), fastest: data.fastest_lap, deltas });
    }

    // ---- Stats: the race in charts, laid out as Apple lays out widgets ----
    // A bento of small and wide cards, each a figure and a chart: where everyone ran lap by lap,
    // the winning margin, who led, the tire strategies, the fastest laps, the race pace, every
    // lap's time, how steady each driver was, race control, and the places made up and lost. It
    // all comes from the race (its cars, their stints, its events) and its trace (every car's gap
    // to the leader after each lap), and it's drawn when the tab opens, at the size it has then.

    const bentoBox = document.getElementById('stat-bento');
    const bento = { data: null, laps: null, width: 0, view: 'positions', pages: {} };
    const svgNode = (tag, attrs, parent) => {
        const node = document.createElementNS(SVG, tag);
        Object.entries(attrs || {}).forEach(([name, value]) => node.setAttribute(name, value));
        if (parent) parent.append(node);
        return node;
    };
    const svgText = (text, attrs, parent) => {
        const node = svgNode('text', attrs, parent);
        node.textContent = text;
        return node;
    };
    // A round step for gridlines and lap labels, so there are about `count` of them
    const roundStep = (range, count) => {
        const rough = Math.max(range, 0.001) / count;
        const power = 10 ** Math.floor(Math.log10(rough));
        return [1, 2, 5, 10].map(m => m * power).find(step => step >= rough) || power * 10;
    };
    const plural = (count, word) => `${count} ${word}${count === 1 ? '' : word.endsWith('h') ? 'es' : 's'}`;

    // One readout for every chart, kept on the page itself so no window's glass can clip it: the
    // value first and strong, then whose it is, keyed by a short stroke of its colour
    const tip = el('div', 'bento-tip');
    tip.hidden = true;
    document.body.append(tip);
    // A mark's colour: a tone's name (a class), or a car's own team colour ({ color })
    const paint = (node, key) => {
        if (key && typeof key === 'object') {
            node.classList.add('tone-team');
            node.style.setProperty('--key', key.color);
        } else if (key) {
            node.classList.add(...String(key).split(' '));
        }
        return node;
    };
    function showTip(event, title, rows) {
        tip.replaceChildren(el('p', 'bento-tip-title', title), ...rows.map(([key, value, label]) => {
            const row = el('p', 'bento-tip-row');
            row.append(paint(el('span', 'bento-key'), key), el('b', '', value), el('span', '', label || ''));
            return row;
        }));
        tip.hidden = false;
        const box = tip.getBoundingClientRect();
        tip.style.left = `${Math.max(8, Math.min(innerWidth - box.width - 8, event.clientX + 14))}px`;
        tip.style.top = `${Math.max(8, event.clientY - box.height - 14)}px`;
    }
    const hideTip = () => { tip.hidden = true; };
    const hover = (node, show) => {
        node.addEventListener('pointermove', show);
        node.addEventListener('pointerleave', hideTip);
        node.classList.add('is-hoverable');
    };

    // The race lap by lap: each car's place, gap to the leader and lap time after every lap (the
    // grid is lap 0), who led, the safety car periods, each car's stops, and its pace on the laps
    // that say something about it (not the first, not a stop's, not behind the safety car)
    function raceModel(data, laps) {
        const cars = data.cars;
        const lapMax = laps.length ? laps[laps.length - 1].lap : 0;
        const place = new Map(cars.map(car => [car.number, []]));
        const gap = new Map(cars.map(car => [car.number, []]));
        const time = new Map(cars.map(car => [car.number, []]));
        const leaders = [];
        laps.forEach((entry, index) => {
            const before = laps[index - 1];
            const order = Object.keys(entry.gaps).sort((a, b) => entry.gaps[a] - entry.gaps[b]);
            order.forEach((key, rank) => {
                const number = Number(key);
                if (!place.has(number)) return;
                place.get(number)[entry.lap] = rank + 1;
                gap.get(number)[entry.lap] = entry.gaps[key];
                if (before && before.gaps[key] !== undefined) {
                    time.get(number)[entry.lap] = entry.leader + entry.gaps[key] - before.leader - before.gaps[key];
                }
            });
            if (entry.lap > 0 && order.length) leaders[entry.lap] = Number(order[0]);
        });

        const events = data.events || [];
        const bands = [];
        let out = null;
        events.filter(event => event.kind === 'control').forEach(event => {
            if (event.code === 'sc_out' && !out) out = event;
            if (event.code === 'green' && out) {
                bands.push({ from: out.lap, to: event.lap, virtual: /VIRTUAL/.test(out.text) });
                out = null;
            }
        });
        if (out) bands.push({ from: out.lap, to: lapMax, virtual: /VIRTUAL/.test(out.text) });
        const neutral = lap => bands.some(band => lap >= band.from && lap <= band.to);
        const pits = new Map(cars.map(car => [car.number, new Set((car.stints || []).slice(1).map(stint => stint.from))]));
        const crashed = new Set(events.filter(event => event.kind === 'crash').map(event => `${event.car}:${event.lap}`));
        const clean = car => time.get(car.number)
            .map((seconds, lap) => (seconds > 0 && lap > 1 && !neutral(lap) && !pits.get(car.number).has(lap)
                && !crashed.has(`${car.number}:${lap}`) ? seconds : null))
            .filter(seconds => seconds !== null && seconds !== undefined);
        const median = list => {
            const sorted = [...list].sort((a, b) => a - b);
            const half = Math.floor(sorted.length / 2);
            return sorted.length % 2 ? sorted[half] : (sorted[half - 1] + sorted[half]) / 2;
        };
        // the median lap, and how far the laps stray from their average (the odd slow one left out)
        const pace = cars.map(car => {
            const run = clean(car);
            if (run.length < 5) return { car, median: null, spread: null };
            const middle = median(run);
            const steady = run.filter(seconds => seconds < middle * 1.04);
            const mean = steady.reduce((sum, seconds) => sum + seconds, 0) / steady.length;
            const spread = Math.sqrt(steady.reduce((sum, seconds) => sum + (seconds - mean) ** 2, 0) / Math.max(1, steady.length - 1));
            return { car, median: middle, spread };
        });
        const winner = cars[0];
        const players = cars.filter(isPlayer).sort((a, b) => a.ai_or_player - b.ai_or_player);
        const featured = [...(isPlayer(winner) ? [] : [winner]), ...players];
        return { data, cars, laps, lapMax, place, gap, time, leaders, bands, neutral, pits, pace, winner, players, featured, events };
    }
    // Each car's colour, the same in every chart, key and readout: the winner white, the players theirs
    const toneOf = (car, model) => (isPlayer(car) ? `tone-p${car.ai_or_player}` : car === model.winner ? 'tone-winner' : 'tone-field');

    // A card: its symbol and title, the figure it leads with and a line under it, then its chart
    function bentoCard(size, symbol, title, { figure, unit, sub, tools, tint } = {}) {
        const card = el('section', `bento-card is-${size}${tint ? ` tint-${tint}` : ''}`);
        const head = el('header', 'bento-head');
        head.append(icon(symbol), el('h3', '', title));
        if (tools) head.append(tools);
        card.append(head);
        if (figure !== undefined && figure !== null) {
            const big = el('p', 'bento-figure', String(figure));
            if (unit) big.append(el('small', '', unit));
            card.append(big);
        }
        if (sub) card.append(el('p', 'bento-sub', sub));
        const plot = el('div', 'bento-plot');
        card.append(plot);
        bentoBox.append(card);
        return plot;
    }
    // A card with pages, like the pit wall's widgets: one page showing, dots under it for the rest,
    // and a click (or Return) turns to the next. Each page has its own symbol, title, colour, figure
    // and chart; the card is as tall as its tallest page, so turning never moves its neighbours.
    function pagedCard(size, id, pages) {
        const card = el('section', `bento-card is-${size} is-paged`);
        card.tabIndex = 0;
        card.setAttribute('role', 'button');
        bentoBox.append(card);
        const show = index => {
            const page = pages[index];
            card.className = `bento-card is-${size} is-paged${page.tint ? ` tint-${page.tint}` : ''}`;
            const head = el('header', 'bento-head');
            head.append(icon(page.symbol), el('h3', '', page.title));
            card.replaceChildren(head);
            if (page.figure !== undefined && page.figure !== null) {
                const big = el('p', 'bento-figure', String(page.figure));
                if (page.unit) big.append(el('small', '', page.unit));
                card.append(big);
            }
            if (page.sub) card.append(el('p', 'bento-sub', page.sub));
            const plot = el('div', 'bento-plot');
            const dots = el('div', 'bento-dots');
            pages.forEach((other, at) => dots.append(el('span', at === index ? 'is-on' : '')));
            card.append(plot, dots);
            page.draw(plot);
            const next = pages[(index + 1) % pages.length].title;
            card.title = `${page.title} · click for ${next}`;
            card.setAttribute('aria-label', `${page.title}, page ${index + 1} of ${pages.length}. Next: ${next}`);
        };
        let tallest = 0;
        pages.forEach((page, index) => {
            show(index);
            tallest = Math.max(tallest, card.offsetHeight);
        });
        card.style.minHeight = `${tallest}px`;
        const start = Math.min(pages.length - 1, bento.pages[id] || 0);
        show(start);
        const turn = () => {
            bento.pages[id] = ((bento.pages[id] || 0) + 1) % pages.length;
            hideTip();
            show(bento.pages[id]);
            card.classList.remove('is-turning');
            void card.offsetWidth;                  // so the turn plays again
            card.classList.add('is-turning');
        };
        card.addEventListener('click', turn);
        card.addEventListener('keydown', event => {
            if (event.key === 'Enter' || event.key === ' ') {
                event.preventDefault();
                turn();
            }
        });
    }
    function chartIn(plot, height, label) {
        const width = Math.max(120, Math.floor(plot.clientWidth));
        const chart = svgNode('svg', { class: 'bento-chart', viewBox: `0 0 ${width} ${height}`, width, height, role: 'img', 'aria-label': label });
        plot.replaceChildren(chart);
        return { chart, width, height };
    }
    function legend(plot, items) {
        const list = el('ul', 'bento-legend');
        items.forEach(([key, text, shape]) => {
            const item = el('li');
            item.append(paint(el('span', `bento-key is-${shape || 'line'}`), key), document.createTextNode(text));
            list.append(item);
        });
        plot.append(list);
    }
    // The laps along the bottom, a few round numbers of them
    function lapLabels(chart, x, y, from, to) {
        const step = roundStep(to - from, 6);
        for (let lap = Math.ceil(Math.max(from, 1) / step) * step; lap <= to; lap += step) {
            svgText(`L${lap}`, { x: x(lap), y, class: 'bento-tick', 'text-anchor': 'middle' }, chart);
        }
    }
    // Behind the safety car (a lap spans from the line before it to its own line): an amber wash;
    // NASCAR's stage ends: a hairline marked S1, S2
    function raceMarks(chart, model, x, top, bottom) {
        model.bands.forEach(band => svgNode('rect', {
            x: x(band.from - 1), y: top, width: Math.max(2, x(band.to) - x(band.from - 1)), height: bottom - top,
            class: `bento-sc${band.virtual ? ' is-virtual' : ''}`
        }, chart));
        ((model.data.stages && model.data.stages.ends) || []).forEach((lap, index) => {
            svgNode('line', { x1: x(lap), x2: x(lap), y1: top, y2: bottom, class: 'bento-stage' }, chart);
            svgText(`S${index + 1}`, { x: x(lap) + 3, y: top + 9, class: 'bento-tick' }, chart);
        });
    }
    // On a line chart the pointer finds the lap: a hairline there, a dot on each line, and the
    // readout lists every featured car at that lap
    function crosshair(chart, { x, lapAt, top, bottom, left, right, title, rows }) {
        const line = svgNode('line', { class: 'bento-cross', y1: top, y2: bottom, visibility: 'hidden' }, chart);
        const dots = svgNode('g', {}, chart);
        const hit = svgNode('rect', { x: left, y: top, width: Math.max(1, right - left), height: Math.max(1, bottom - top), class: 'bento-hit' }, chart);
        hit.addEventListener('pointermove', event => {
            const box = chart.getBoundingClientRect();
            const scale = box.width / Number(chart.getAttribute('width'));
            const lap = lapAt((event.clientX - box.left) / scale);
            const list = rows(lap);
            if (!list.length) {
                hideTip();
                return;
            }
            line.setAttribute('x1', x(lap));
            line.setAttribute('x2', x(lap));
            line.setAttribute('visibility', 'visible');
            dots.replaceChildren(...list.filter(row => row[3] !== undefined && row[3] !== null)
                .map(row => paint(svgNode('circle', { cx: x(lap), cy: row[3], r: 4, class: 'bento-dot' }), row[0])));
            showTip(event, title(lap), list);
        });
        hit.addEventListener('pointerleave', () => {
            line.setAttribute('visibility', 'hidden');
            dots.replaceChildren();
            hideTip();
        });
    }
    const pathOf = (values, x, y) => {
        let d = '';
        values.forEach((value, lap) => {
            if (value === undefined || value === null) return;
            d += `${d ? 'L' : 'M'}${x(lap).toFixed(1)},${y(value).toFixed(1)}`;
        });
        return d;
    };
    // A bar with its data end rounded and its baseline end square
    function barPath(left, width, base, end) {
        const r = Math.min(3, width / 2, Math.abs(end - base));
        const up = end < base;
        const tip = up ? end + r : end - r;
        return `M${left},${base}V${tip}Q${left},${end} ${left + r},${end}H${left + width - r}Q${left + width},${end} ${left + width},${tip}V${base}Z`;
    }
    const tickTime = (seconds, step) => {
        const digits = step < 1 ? 1 : 0;
        if (seconds < 60) return seconds.toFixed(digits);
        const rest = seconds % 60;
        return `${Math.floor(seconds / 60)}:${rest < 10 ? '0' : ''}${rest.toFixed(digits)}`;
    };

    // Positions (or gaps to the leader), lap by lap: the field in faint lines, the winner and the
    // players over them, each labelled where it finished
    function drawPositions(plot, model, view) {
        const gaps = view === 'gaps';
        const { chart, width, height } = chartIn(plot, 200, gaps ? 'Every car\'s gap to the leader, lap by lap' : 'Every car\'s place, lap by lap');
        const pad = { left: 32, right: 92, top: 8, bottom: 22 };
        const right = width - pad.right;
        const bottom = height - pad.bottom;
        const lapMax = Math.max(1, model.lapMax);
        const x = lap => pad.left + (lap / lapMax) * (right - pad.left);
        const values = car => (gaps ? model.gap : model.place).get(car.number);
        const n = model.cars.length;
        let y;
        const ticks = [];
        if (gaps) {
            // the scale fits the featured cars and most of the field; a car laps down runs along the bottom
            const share = (list, part) => (list.length ? [...list].sort((a, b) => a - b)[Math.floor((list.length - 1) * part)] : 0);
            const field = model.cars.flatMap(car => values(car).filter(value => value !== undefined));
            const ours = model.featured.flatMap(car => values(car).filter(value => value !== undefined));
            const reach = Math.max(5, share(ours, 0.95), share(field, 0.75));
            const step = roundStep(reach, 4);
            const max = Math.ceil(reach / step) * step;
            y = value => pad.top + (Math.min(value, max) / max) * (bottom - pad.top);
            for (let value = 0; value <= max; value += step) ticks.push([value, value ? `+${value}s` : 'Lead']);
        } else {
            y = value => pad.top + ((value - 1) / Math.max(1, n - 1)) * (bottom - pad.top);
            const step = n > 24 ? 10 : 5;
            ticks.push([1, 'P1']);
            for (let value = step; value <= n; value += step) ticks.push([value, `P${value}`]);
        }
        ticks.forEach(([value, text]) => {
            svgNode('line', { x1: pad.left, x2: right, y1: y(value), y2: y(value), class: 'bento-grid' }, chart);
            svgText(text, { x: pad.left - 6, y: y(value) + 3.5, class: 'bento-tick', 'text-anchor': 'end' }, chart);
        });
        raceMarks(chart, model, x, pad.top, bottom);
        lapLabels(chart, x, height - 4, 0, model.lapMax);
        model.cars.filter(car => !model.featured.includes(car))
            .forEach(car => svgNode('path', { d: pathOf(values(car), x, y), class: 'bento-line tone-field' }, chart));
        const ends = [];
        [...model.featured].reverse().forEach(car => {
            const line = values(car);
            svgNode('path', { d: pathOf(line, x, y), class: `bento-line ${toneOf(car, model)}` }, chart);
            const lap = line.length - 1;
            if (lap >= 0) ends.push({ car, lap, y: y(line[lap]), value: line[lap] });
        });
        // the labels to the right, nudged apart where they'd touch, each joined to its line's end
        ends.sort((a, b) => a.y - b.y);
        let floor = -Infinity;
        ends.forEach(end => {
            end.at = Math.max(end.y, floor + 14);
            floor = end.at;
        });
        const over = floor - bottom;
        if (over > 0) ends.forEach(end => { end.at -= over; });
        ends.forEach(end => {
            const tone = toneOf(end.car, model);
            if (Math.abs(end.at - end.y) > 1 || end.lap < model.lapMax) {
                svgNode('polyline', { points: `${x(end.lap) + 5},${end.y} ${right + 6},${end.at}`, class: 'bento-leader' }, chart);
            }
            svgNode('circle', { cx: x(end.lap), cy: end.y, r: 4, class: `bento-dot ${tone}` }, chart);
            const figure = gaps ? (end.value ? `+${end.value.toFixed(1)}s` : 'Lead') : `P${end.value}`;
            svgText(`${end.car.out ? 'Out' : figure} ${surname(end.car.name)}`, { x: right + 9, y: end.at + 4, class: 'bento-label' }, chart);
        });
        crosshair(chart, {
            x, top: pad.top, bottom, left: pad.left, right,
            lapAt: px => Math.max(0, Math.min(model.lapMax, Math.round(((px - pad.left) / (right - pad.left)) * lapMax))),
            title: lap => (lap ? `Lap ${lap}${model.neutral(lap) ? ' · safety car' : ''}` : 'The grid'),
            rows: lap => {
                const rows = model.featured.filter(car => values(car)[lap] !== undefined).map(car => {
                    const value = values(car)[lap];
                    return [toneOf(car, model), gaps ? (value ? `+${value.toFixed(2)}s` : 'Lead') : `P${value}`, car.name, y(value)];
                });
                const leader = model.cars.find(car => model.place.get(car.number)[lap] === 1);
                if (leader && !model.featured.includes(leader)) rows.unshift(['tone-field', 'P1', leader.name]);
                return rows;
            }
        });
        legend(plot, [
            ...model.featured.map(car => [toneOf(car, model), car === model.winner ? `${surname(car.name)} (winner)` : surname(car.name)]),
            ['tone-field', 'The field'],
            ...(model.bands.length ? [['tone-sc', 'Safety car', 'band']] : [])
        ]);
    }

    // The winning margin, lap by lap: how far the winner was ahead of the car that finished second
    function drawMargin(plot, model) {
        const [first, second] = model.cars;
        const { chart, width, height } = chartIn(plot, 62, `${first.name} against ${second.name}, lap by lap`);
        const line = [];
        model.laps.forEach(entry => {
            const a = entry.gaps[first.number];
            const b = entry.gaps[second.number];
            if (entry.lap > 0 && a !== undefined && b !== undefined) line[entry.lap] = b - a;
        });
        const known = line.filter(value => value !== undefined);
        if (!known.length) return;
        const hi = Math.max(1, ...known);
        const lo = Math.min(0, ...known);
        const pad = { left: 2, right: 6, top: 6, bottom: 16 };
        const right = width - pad.right;
        const bottom = height - pad.bottom;
        const x = lap => pad.left + ((lap - 1) / Math.max(1, model.lapMax - 1)) * (right - pad.left);
        const y = value => pad.top + ((hi - value) / (hi - lo)) * (bottom - pad.top);
        const tone = 'tone-tint';
        const firstLap = line.findIndex(value => value !== undefined);
        const lastLap = line.length - 1;
        svgNode('line', { x1: pad.left, x2: right, y1: y(0), y2: y(0), class: 'bento-grid is-zero' }, chart);
        const d = pathOf(line, x, y);
        svgNode('path', { d: `${d}L${x(lastLap)},${y(0)}L${x(firstLap)},${y(0)}Z`, class: `bento-area ${tone}` }, chart);
        svgNode('path', { d, class: `bento-line ${tone}` }, chart);
        svgNode('circle', { cx: x(lastLap), cy: y(line[lastLap]), r: 4, class: `bento-dot ${tone}` }, chart);
        svgText('L1', { x: pad.left, y: height - 2, class: 'bento-tick' }, chart);
        svgText(`L${model.lapMax}`, { x: right, y: height - 2, class: 'bento-tick', 'text-anchor': 'end' }, chart);
        crosshair(chart, {
            x, top: pad.top, bottom, left: pad.left, right,
            lapAt: px => Math.max(1, Math.min(lastLap, Math.round(1 + ((px - pad.left) / (right - pad.left)) * (model.lapMax - 1)))),
            title: lap => `Lap ${lap}`,
            rows: lap => (line[lap] === undefined ? [] : [[tone, `${line[lap] >= 0 ? '+' : '−'}${Math.abs(line[lap]).toFixed(2)}s`,
                line[lap] >= 0 ? `${surname(first.name)} ahead of ${surname(second.name)}` : `${surname(second.name)} ahead of ${surname(first.name)}`, y(line[lap])]])
        });
    }

    // Who led, lap by lap: one strip across the race, a block for each spell in front
    function drawLeaders(plot, model, ranked) {
        const { chart, width } = chartIn(plot, 30, 'Who led, lap by lap');
        const carOf = number => model.cars.find(car => car.number === number);
        // the winner white and the players theirs, as everywhere; anyone else who led, in their team's colour
        const keyOf = number => {
            const car = carOf(number);
            if (!car) return 'tone-grey-1';
            return model.featured.includes(car) ? toneOf(car, model) : { color: teamColor(car) };
        };
        const spells = [];
        model.leaders.forEach((number, lap) => {
            const last = spells[spells.length - 1];
            if (last && last.number === number && last.to === lap - 1) last.to = lap;
            else spells.push({ number, from: lap, to: lap });
        });
        const x = lap => 1 + ((lap - 1) / Math.max(1, model.lapMax)) * (width - 2);
        spells.forEach(spell => {
            const block = paint(svgNode('rect', {
                x: x(spell.from) + 1, y: 4, width: Math.max(2, x(spell.to + 1) - x(spell.from) - 2), height: 12, rx: 3, class: 'bento-fill'
            }, chart), keyOf(spell.number));
            const laps = spell.to - spell.from + 1;
            hover(block, event => showTip(event, spell.from === spell.to ? `Lap ${spell.from}` : `Laps ${spell.from}–${spell.to}`,
                [[keyOf(spell.number), plural(laps, 'lap'), `led by ${carOf(spell.number) ? carOf(spell.number).name : `#${spell.number}`}`]]));
        });
        svgText('L1', { x: 1, y: 29, class: 'bento-tick' }, chart);
        svgText(`L${model.lapMax}`, { x: width - 1, y: 29, class: 'bento-tick', 'text-anchor': 'end' }, chart);
        legend(plot, ranked.slice(0, 3).map(([number, laps]) => [keyOf(number), `${surname(carOf(number) ? carOf(number).name : `#${number}`)} ${laps}`, 'dot']));
    }

    // The tire strategies: a row a car in finishing order, a bar a stint in the compound's colour
    // (Formula 1), or a set of tires (NASCAR), broken where the car stopped
    function drawTires(plot, model) {
        const n = model.cars.length;
        const row = 9;
        const pitch = n > 24 ? 13 : 15;
        const labels = 104;
        const height = n * pitch + 14;
        const { chart, width } = chartIn(plot, height, 'Each driver\'s stints, in finishing order');
        const right = width - 2;
        const lapMax = Math.max(1, model.lapMax);
        const x = lap => labels + (lap / lapMax) * (right - labels);
        const names = { S: 'Soft', M: 'Medium', H: 'Hard' };
        const compounds = Boolean(model.data.rules && model.data.rules.compounds);
        const defs = svgNode('defs', {}, chart);
        const wearTone = life => (life > 60 ? 'tone-up' : life > 30 ? 'tone-sc-solid' : 'tone-down');
        model.cars.forEach((car, index) => {
            const top = index * pitch;
            const featured = model.featured.includes(car);
            const middle = top + row / 2 + 4;
            svgText(String(index + 1), { x: 14, y: middle, class: 'bento-tick', 'text-anchor': 'end' }, chart);
            // the car's colour by its name, as in the tables: its team's, or the player's
            svgNode('rect', { x: 21, y: top - 1, width: 3, height: row + 2, rx: 1.5, fill: teamColor(car) }, chart);
            svgText(surname(car.name), { x: 30, y: middle, class: `bento-name${featured ? ' is-featured' : ''}` }, chart);
            (car.stints || []).forEach((stint, stintIndex) => {
                const left = x(stint.from - 1) + 1;
                const barWidth = Math.max(2, x(stint.to) - 1 - left);
                const life = typeof stint.life === 'number' ? stint.life : null;
                const bar = svgNode('rect', { x: left, y: top, width: barWidth, height: row, rx: 3, class: 'bento-fill' }, chart);
                let key = stint.compound ? `tone-${stint.compound}` : 'tone-set';
                if (stint.compound) {
                    paint(bar, key);
                } else if (life !== null) {
                    // no compounds (NASCAR): the set wearing from fresh (green) through yellow and orange
                    // toward gone (red), as far along as it got before the stop
                    const id = `wear-${car.number}-${stintIndex}`;
                    const worn = Math.max(0.02, (100 - life) / 100);
                    const fade = svgNode('linearGradient', { id, gradientUnits: 'userSpaceOnUse', x1: left, x2: left + barWidth / worn, y1: 0, y2: 0 }, defs);
                    [[0, '#30d158'], [0.4, '#ffd60a'], [0.7, '#ff9f0a'], [1, '#ff453a']]
                        .forEach(([offset, color]) => svgNode('stop', { offset, 'stop-color': color }, fade));
                    bar.setAttribute('fill', `url(#${id})`);
                    bar.setAttribute('fill-opacity', '0.9');
                    bar.classList.remove('bento-fill');
                    key = wearTone(life);
                } else {
                    paint(bar, key);
                }
                const laps = stint.to - stint.from + 1;
                hover(bar, event => showTip(event, car.name, [[key,
                    stint.compound ? names[stint.compound] : `Set ${stintIndex + 1}`,
                    `laps ${stint.from}–${stint.to} · ${plural(laps, 'lap')}${life !== null ? ` · ${life}% tire left` : ''}`]]));
            });
            if (car.out) {
                svgText('Out', { x: x(car.out_lap) + 4, y: middle, class: 'bento-tick' }, chart);
            }
        });
        lapLabels(chart, x, height - 1, 0, model.lapMax);
        legend(plot, compounds ? [['tone-S', 'Soft', 'dot'], ['tone-M', 'Medium', 'dot'], ['tone-H', 'Hard', 'dot']]
            : [['tone-wear', 'Tire wear over a stint: fresh to worn', 'wear']]);
    }

    // A short ranking: the best first with its figure, the rest with a bar for how far off it they
    // were; a player outside the top five gets a row of their own under a hairline
    function drawRanks(plot, model, rows, { best, behind, bar = 'gap' }) {
        const list = el('ol', 'bento-ranks');
        const top = rows.slice(0, 5);
        const extra = rows.filter((row, index) => index >= 5 && isPlayer(row.car));
        const span = Math.max(...[...top, ...extra].map(row => (bar === 'gap' ? row.value - rows[0].value : row.value)), 0.001);
        [...top, ...extra].forEach(row => {
            const index = rows.indexOf(row);
            const item = el('li', index >= 5 ? 'is-extra' : '');
            // the car's colour by its name, as in the tables: its team's, or the player's
            const name = el('span', 'bento-rank-name');
            const team = el('i', 'team-bar');
            team.style.setProperty('--team', teamColor(row.car));
            name.append(team, document.createTextNode(surname(row.car.name)));
            const track = el('span', 'bento-track');
            const length = bar === 'gap' ? row.value - rows[0].value : row.value;
            if (index === 0 && bar === 'gap') {
                track.append(el('i', 'bento-key tone-tint is-dot'));
            } else {
                const fill = el('i', 'bento-bar tone-tint');
                fill.style.width = `${Math.max(6, (length / span) * 100)}%`;
                track.append(fill);
            }
            item.title = `${row.car.name}: ${best(row)}`;
            item.append(el('span', 'bento-rank', String(index + 1)), name, track,
                el('span', 'bento-value', index === 0 || bar !== 'gap' ? best(row) : behind(row)));
            list.append(item);
        });
        plot.replaceChildren(list);
    }

    // Every lap's time, for the winner and the players: a stop's lap runs off the top (marked),
    // and laps behind the safety car are shaded
    function drawLapTimes(plot, model) {
        const { chart, width, height } = chartIn(plot, 200, 'Lap times, lap by lap');
        const pad = { left: 44, right: 8, top: 8, bottom: 22 };
        const right = width - pad.right;
        const bottom = height - pad.bottom;
        const cleanOf = car => model.time.get(car.number)
            .map((seconds, lap) => (seconds > 0 && lap > 1 && !model.neutral(lap) && !model.pits.get(car.number).has(lap) ? seconds : null))
            .filter(seconds => seconds !== null && seconds !== undefined);
        const all = model.featured.flatMap(cleanOf).sort((a, b) => a - b);
        if (!all.length) return;
        const fastest = all[0];
        const slow = all[Math.floor((all.length - 1) * 0.96)];
        const span = Math.max(0.6, slow - fastest);
        const lo = fastest - span * 0.12;
        const hi = slow + span * 0.2;
        const x = lap => pad.left + ((lap - 1) / Math.max(1, model.lapMax - 1)) * (right - pad.left);
        const y = seconds => pad.top + ((hi - Math.max(lo, Math.min(hi, seconds))) / (hi - lo)) * (bottom - pad.top);
        const step = roundStep(hi - lo, 4);
        for (let value = Math.ceil(lo / step) * step; value <= hi; value += step) {
            svgNode('line', { x1: pad.left, x2: right, y1: y(value), y2: y(value), class: 'bento-grid' }, chart);
            svgText(tickTime(value, step), { x: pad.left - 6, y: y(value) + 4, class: 'bento-tick', 'text-anchor': 'end' }, chart);
        }
        raceMarks(chart, model, lap => x(lap + 0.5), pad.top, bottom);
        lapLabels(chart, x, height - 4, 1, model.lapMax);
        [...model.featured].reverse().forEach(car => {
            const line = model.time.get(car.number).map((seconds, lap) => (lap >= 1 ? seconds : undefined));
            const tone = toneOf(car, model);
            svgNode('path', { d: pathOf(line, x, y), class: `bento-line ${tone}` }, chart);
            model.pits.get(car.number).forEach(lap => {
                if (line[lap] !== undefined) svgNode('circle', { cx: x(lap), cy: y(line[lap]), r: 3, class: `bento-pit ${tone}` }, chart);
            });
        });
        crosshair(chart, {
            x, top: pad.top, bottom, left: pad.left, right,
            lapAt: px => Math.max(1, Math.min(model.lapMax, Math.round(1 + ((px - pad.left) / (right - pad.left)) * (model.lapMax - 1)))),
            title: lap => `Lap ${lap}${model.neutral(lap) ? ' · safety car' : ''}`,
            rows: lap => model.featured.filter(car => model.time.get(car.number)[lap] > 0).map(car => {
                const seconds = model.time.get(car.number)[lap];
                return [toneOf(car, model), lapText(seconds), `${car.name}${model.pits.get(car.number).has(lap) ? ' · pit stop' : ''}`, y(seconds)];
            })
        });
        legend(plot, [
            ...model.featured.map(car => [toneOf(car, model), surname(car.name)]),
            ['tone-pit', 'Pit stop', 'ring'],
            ...(model.bands.length ? [['tone-sc', 'Safety car', 'band']] : [])
        ]);
    }

    // Race control along the race: the safety cars, the crashes, the weather turning, the stage ends
    function drawControl(plot, model) {
        const { chart, width } = chartIn(plot, 34, 'Race control, lap by lap');
        const x = lap => 2 + (lap / Math.max(1, model.lapMax)) * (width - 4);
        svgNode('rect', { x: 2, y: 10, width: width - 4, height: 4, rx: 2, class: 'bento-rail' }, chart);
        const marks = [];
        const log = [];
        model.bands.forEach(band => {
            const block = svgNode('rect', {
                x: x(band.from - 1), y: 5, width: Math.max(3, x(band.to) - x(band.from - 1)), height: 14, rx: 3,
                class: `bento-fill tone-sc-solid${band.virtual ? ' is-virtual' : ''}`
            }, chart);
            hover(block, event => showTip(event, `Laps ${band.from}–${band.to}`, [['tone-sc-solid', band.virtual ? 'Virtual safety car' : 'Safety car', plural(band.to - band.from + 1, 'lap')]]));
            marks.push('sc');
            log.push({ lap: band.from, laps: band.from === band.to ? `L${band.from}` : `L${band.from}–${band.to}`, tone: 'tone-sc-solid',
                       text: band.virtual ? 'Virtual safety car' : 'Safety car' });
        });
        const tick = (lap, key, title, text) => {
            const mark = svgNode('rect', { x: x(lap - 0.5) - 1.5, y: 3, width: 3, height: 18, rx: 1.5, class: `bento-fill ${key}` }, chart);
            hover(mark, event => showTip(event, `Lap ${Math.floor(lap)}`, [[key, title, text]]));
        };
        const sentence = text => text.charAt(0).toUpperCase() + text.slice(1).toLowerCase();
        model.events.filter(event => event.kind === 'crash').forEach(event => {
            tick(event.lap, 'tone-crash', 'Crash', event.text);
            marks.push('crash');
            const car = model.cars.find(other => other.number === event.car);
            log.push({ lap: event.lap, laps: `L${event.lap}`, tone: 'tone-crash', text: car ? `${surname(car.name)} crashed` : 'Crash' });
        });
        model.events.filter(event => event.kind === 'weather' && event.code === 'change').forEach(event => {
            tick(event.lap, 'tone-weather', 'Weather', event.text.toLowerCase());
            marks.push('weather');
            log.push({ lap: event.lap, laps: `L${event.lap}`, tone: 'tone-weather', text: sentence(event.text.split(' · ')[0]) });
        });
        ((model.data.stages && model.data.stages.ends) || []).forEach((lap, index) => {
            tick(lap + 0.5, 'tone-stage', `End of stage ${index + 1}`, '');
            marks.push('stage');
            log.push({ lap: lap + 0.5, laps: `L${lap}`, tone: 'tone-stage', text: `End of stage ${index + 1}` });
        });
        svgText('L1', { x: 2, y: 33, class: 'bento-tick' }, chart);
        svgText(`L${model.lapMax}`, { x: width - 2, y: 33, class: 'bento-tick', 'text-anchor': 'end' }, chart);
        // what happened, in order: the lap, then what, keyed by the mark's colour (the first few; the rest are on the line)
        log.sort((a, b) => a.lap - b.lap);
        const list = el('ol', 'bento-log');
        const shown = log.length > 6 ? 5 : log.length;
        log.slice(0, shown).forEach(entry => {
            const item = el('li');
            item.append(el('span', 'bento-rank', entry.laps), el('i', `bento-key ${entry.tone} is-dot`), el('span', '', entry.text));
            list.append(item);
        });
        if (log.length > shown) list.append(el('li', 'is-more', `and ${log.length - shown} more, on the line above`));
        if (!log.length) list.append(el('li', 'is-more', 'Green all the way'));
        plot.append(list);
    }

    // Places made up (up, green) and lost (down, red) from the grid, a column a car in finishing order
    function drawGains(plot, model) {
        const n = model.cars.length;
        const { chart, width, height } = chartIn(plot, 142, 'Places made up or lost from the grid, in finishing order');
        const pad = { left: 32, right: 4, top: 14, bottom: 34 };
        const changes = model.cars.map((car, index) => (car.grid ? car.grid - (index + 1) : 0));
        // the scale: the most places anyone moved, rounded up to the next five
        const max = Math.max(5, Math.ceil(Math.max(...changes.map(Math.abs)) / 5) * 5);
        const middle = pad.top + (height - pad.top - pad.bottom) / 2;
        const half = (height - pad.top - pad.bottom) / 2;
        const slot = (width - pad.left - pad.right) / n;
        const barWidth = Math.min(14, Math.max(3, slot - 2));
        [max, 0, -max].forEach(value => {
            const y = middle - (value / max) * half;
            svgNode('line', { x1: pad.left, x2: width - pad.right, y1: y, y2: y, class: `bento-grid${value ? '' : ' is-zero'}` }, chart);
            svgText(value > 0 ? `+${value}` : value < 0 ? `−${-value}` : '0', { x: pad.left - 6, y: y + 4, class: 'bento-tick', 'text-anchor': 'end' }, chart);
        });
        const up = Math.max(...changes);
        const down = Math.min(...changes);
        model.cars.forEach((car, index) => {
            const change = changes[index];
            const center = pad.left + slot * index + slot / 2;
            const end = middle - (change / max) * half;
            const tone = change > 0 ? 'tone-up' : change < 0 ? 'tone-down' : 'tone-flat';
            // a player's column is lit in their colour, as their row is in the tables, and named under it
            if (isPlayer(car)) {
                svgNode('rect', { x: center - slot / 2 + 1, y: pad.top - 8, width: slot - 2, height: height - pad.top - pad.bottom + 16, rx: 5,
                                  class: `bento-lit ${toneOf(car, model)}` }, chart);
                svgText(surname(car.name), { x: center, y: height - 17, class: 'bento-label', 'text-anchor': 'middle' }, chart);
            }
            if (change) {
                svgNode('path', { d: barPath(center - barWidth / 2, barWidth, middle, end), class: `bento-fill ${tone}` }, chart);
            } else {
                svgNode('circle', { cx: center, cy: middle, r: 2, class: 'bento-fill tone-flat' }, chart);
            }
            // the most made up and the most lost, labelled at the bar's end
            if ((change === up && up > 0 && changes.indexOf(up) === index) || (change === down && down < 0 && changes.indexOf(down) === index)) {
                svgText(change > 0 ? `+${change}` : `−${-change}`, { x: center, y: change > 0 ? end - 3 : end + 10, class: 'bento-label', 'text-anchor': 'middle' }, chart);
            }
            const hit = svgNode('rect', { x: center - slot / 2, y: pad.top - 10, width: slot, height: height - pad.top, class: 'bento-hit is-bar' }, chart);
            hover(hit, event => showTip(event, car.name, [[tone, change > 0 ? `+${change}` : change < 0 ? `−${-change}` : '±0',
                car.grid ? `P${car.grid} on the grid → P${index + 1}` : `finished P${index + 1}`]]));
        });
        const labelStep = n > 24 ? 10 : 5;
        [1, ...Array.from({ length: Math.floor(n / labelStep) }, (_, i) => (i + 1) * labelStep)].forEach(place => {
            svgText(`P${place}`, { x: pad.left + slot * (place - 1) + slot / 2, y: height - 2, class: 'bento-tick', 'text-anchor': 'middle' }, chart);
        });
        legend(plot, [['tone-up', 'Places made up', 'dot'], ['tone-down', 'Places lost', 'dot']]);
    }

    function drawBento() {
        const { data, laps } = bento;
        if (!bentoBox || !data || !laps || bentoBox.offsetParent === null) return;      // drawn when the tab opens
        const width = bentoBox.clientWidth;
        if (width === bento.width && bentoBox.childElementCount) return;
        bento.width = width;
        hideTip();
        bentoBox.replaceChildren();
        const model = raceModel(data, laps);
        if (!model.lapMax || model.cars.length < 2) return;
        const [first, second] = model.cars;

        // Lap by lap, three ways: Positions | Gaps | Lap times
        const views = el('div', 'mini-switch bento-switch');
        const lapPlot = bentoCard('wide', 'list.number', 'Lap by lap', { tools: views });
        const drawLaps = view => (view === 'times' ? drawLapTimes(lapPlot, model) : drawPositions(lapPlot, model, view));
        [['positions', 'Positions'], ['gaps', 'Gaps'], ['times', 'Lap times']].forEach(([view, text]) => {
            const button = el('button', 'mini-option', text);
            button.type = 'button';
            button.setAttribute('aria-pressed', String(bento.view === view));
            button.addEventListener('click', () => {
                bento.view = view;
                views.querySelectorAll('.mini-option').forEach(other => other.setAttribute('aria-pressed', String(other === button)));
                hideTip();
                drawLaps(view);
            });
            views.append(button);
        });
        drawLaps(bento.view);

        const margin = second.out ? null : second.total_race_time - first.total_race_time;
        drawMargin(bentoCard('small', 'stopwatch', 'Winning margin', {
            figure: margin === null ? 'A lap+' : margin < 10 ? margin.toFixed(2) : margin.toFixed(1), unit: margin === null ? '' : 's',
            sub: `${surname(first.name)} over ${surname(second.name)}`, tint: 'green'
        }), model);

        const led = new Map();
        model.leaders.forEach(number => led.set(number, (led.get(number) || 0) + 1));
        const ranked = [...led.entries()].sort((a, b) => b[1] - a[1]);
        const topLeader = model.cars.find(car => car.number === ranked[0][0]);
        drawLeaders(bentoCard('small', 'arrow.left.arrow.right', 'Lead changes', {
            figure: data.lead_changes || 0,
            sub: `${topLeader ? surname(topLeader.name) : 'The leader'} led ${ranked[0][1]} of ${model.lapMax}`
        }), model, ranked);

        const stops = model.cars.reduce((sum, car) => sum + (car.stops || 0), 0);
        drawTires(bentoCard('wide', 'tirepressure', 'Tire strategy', {
            sub: `${plural(stops, 'stop')} in all · one row a car, in finishing order`
        }), model);

        // Pace, a card of three pages: the fastest laps, the race pace, how steady
        const pages = [];
        const timed = model.cars.filter(car => car.best_lap).map(car => ({ car, value: car.best_lap })).sort((a, b) => a.value - b.value);
        if (timed.length) {
            const fastest = data.fastest_lap;
            pages.push({
                symbol: 'stopwatch.fill', title: 'Fastest laps', tint: 'purple', figure: lapText(timed[0].value),
                sub: `${surname(timed[0].car.name)}${fastest && fastest.lap ? `, lap ${fastest.lap}` : ''}`,
                draw: plot => drawRanks(plot, model, timed, { best: row => lapText(row.value), behind: row => `+${(row.value - timed[0].value).toFixed(3)}` })
            });
        }
        const paced = model.pace.filter(row => row.median).map(row => ({ car: row.car, value: row.median })).sort((a, b) => a.value - b.value);
        if (paced.length) {
            pages.push({
                symbol: 'speedometer', title: 'Race pace', tint: 'orange', figure: lapText(paced[0].value),
                sub: `${surname(paced[0].car.name)}'s median green-flag lap`,
                draw: plot => drawRanks(plot, model, paced, { best: row => lapText(row.value), behind: row => `+${(row.value - paced[0].value).toFixed(3)}` })
            });
        }
        const steady = model.pace.filter(row => row.spread !== null).map(row => ({ car: row.car, value: row.spread })).sort((a, b) => a.value - b.value);
        if (steady.length) {
            pages.push({
                symbol: 'metronome.fill', title: 'Consistency', tint: 'mint', figure: `±${steady[0].value.toFixed(3)}`, unit: 's',
                sub: `${surname(steady[0].car.name)}, the steadiest laps`,
                draw: plot => drawRanks(plot, model, steady, { best: row => `±${row.value.toFixed(3)}`, behind: row => `±${row.value.toFixed(3)}`, bar: 'size' })
            });
        }
        if (pages.length) pagedCard('small', 'pace', pages);

        const cautions = model.events.filter(event => event.kind === 'control' && event.code === 'sc_out').length;
        const crashes = model.events.filter(event => event.kind === 'crash').length;
        drawControl(bentoCard('small', 'flag.2.crossed.fill', 'Race control', {
            figure: cautions, unit: cautions === 1 ? 'safety car' : 'safety cars',
            sub: crashes ? plural(crashes, 'crash') : 'No crashes', tint: 'yellow'
        }), model);

        const changes = model.cars.map((car, index) => ({ car, change: car.grid ? car.grid - (index + 1) : 0 }));
        const mover = changes.reduce((best, row) => (row.change > best.change ? row : best), changes[0]);
        drawGains(bentoCard('wide', 'arrow.up.arrow.down', 'Places gained', {
            figure: mover.change > 0 ? `+${mover.change}` : '0',
            sub: mover.change > 0 ? `${surname(mover.car.name)} made up the most` : 'Nobody made up a place', tint: 'green'
        }), model);
    }
    if (bentoBox) new ResizeObserver(() => drawBento()).observe(bentoBox);


    // The four views: Results stays in place (unseen) under the others, so the board keeps its size
    const endViews = { results: 'end-results', story: 'end-story', numbers: 'end-numbers', board: 'end-board' };
    const viewTabs = [...document.querySelectorAll('.end-switch .mini-option')];
    viewTabs.forEach(option => option.addEventListener('click', () => {
        viewTabs.forEach(other => other.setAttribute('aria-pressed', String(other === option)));
        Object.entries(endViews).forEach(([name, id]) => {
            const view = document.getElementById(id);
            if (name === 'results') {
                view.classList.toggle('is-away', option.dataset.show !== 'results');
            } else {
                view.hidden = name !== option.dataset.show;
            }
        });
        if (option.dataset.show === 'story' && document.getElementById('feed-new')) {
            document.getElementById('feed-new').hidden = true;      // seen
        }
        // names drawn while their tab was hidden are measured now, and scroll if they're long
        fitNames(document.getElementById(endViews[option.dataset.show]));
        if (option.dataset.show === 'numbers') drawBento();
        else hideTip();
    }));

    // ---- Export: the results as a spreadsheet (CSV), or the race written up (Markdown) ----
    let raceForExport = null;
    // a menu that opens over the button, like a pull-down button's on Apple's platforms
    const exportButton = document.getElementById('export-button');
    const exportMenu = document.getElementById('export-menu');
    function showExportMenu(open) {
        exportMenu.hidden = !open;
        exportButton.setAttribute('aria-expanded', String(open));
        if (open) exportMenu.querySelector('.export-item').focus({ preventScroll: true });
    }
    exportButton.addEventListener('click', () => exportMenu && showExportMenu(exportMenu.hidden));
    document.addEventListener('click', event => {
        if (exportMenu && !exportMenu.hidden && !event.target.closest('.export-wrap')) showExportMenu(false);
    });
    document.addEventListener('keydown', event => {
        if (event.key === 'Escape' && exportMenu && !exportMenu.hidden) {
            showExportMenu(false);
            exportButton.focus({ preventScroll: true });
        }
    });
    function download(name, type, text) {
        const link = el('a');
        link.href = URL.createObjectURL(new Blob([text], { type }));
        link.download = name;
        document.body.append(link);
        link.click();
        link.remove();
        setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    }
    function exportRace(kind) {
        const data = raceForExport;
        if (!data) {
            return;
        }
        const leader = data.cars[0].total_race_time;
        const rows = data.cars.map((car, index) => ({
            pos: index + 1, car: car.number, driver: car.name, flag: car.flag || '', age: car.age || '',
            gap: car.out ? `Out (lap ${car.out_lap}, ${outWhy(car)})` : index ? `+${(car.total_race_time - leader).toFixed(2)}` : 'Winner',
            total: car.out ? '' : car.total_race_time.toFixed(2),
            stops: car.stops, best: car.best_lap ? car.best_lap.toFixed(3) : '', who: isPlayer(car) ? `Player ${car.ai_or_player}` : 'AI'
        }));
        const now = new Date();
        const stamp = `${now.getFullYear()}${String(now.getMonth() + 1).padStart(2, '0')}${String(now.getDate()).padStart(2, '0')}-${String(now.getHours()).padStart(2, '0')}${String(now.getMinutes()).padStart(2, '0')}`;
        const file = `rs24-${data.track ? data.track.id : 'race'}-${stamp}`;
        const columns = [['Pos', 'pos'], ['Car', 'car'], ['Driver', 'driver'], ['Country', 'flag'], ['Age', 'age'], ['Gap', 'gap'],
            ['Total time (s)', 'total'], ['Stops', 'stops'], ['Best lap (s)', 'best'], ['Driven by', 'who']];
        if (kind === 'csv') {
            const cell = value => (/[",\n]/.test(String(value)) ? `"${String(value).replace(/"/g, '""')}"` : String(value));
            const lines = [columns.map(([title]) => title), ...rows.map(row => columns.map(([, key]) => row[key]))];
            download(`${file}.csv`, 'text/csv;charset=utf-8', `\ufeff${lines.map(line => line.map(cell).join(',')).join('\n')}\n`);
            return;
        }
        const story = data.aftermath || [];
        const track = data.track || {};
        const text = [
            `# RS24: ${track.event ? track.event.title : track.name || 'Race'}`,
            '',
            `${track.event ? `${track.event.running > 1 ? `${ordinal(track.event.running)} running` : 'Inaugural'} · ${track.name} · ` : ''}${track.location || ''} · ${data.lap_count} laps · ${track.weather ? track.weather.condition : ''} · ${now.toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' })}`,
            '',
            data.winner_quote ? `> “${data.winner_quote}”\n> ${data.cars[0].name}, race winner\n` : '',
            '## Results',
            '',
            `| ${columns.map(([title]) => title).join(' | ')} |`,
            `| ${columns.map(() => '---').join(' | ')} |`,
            ...rows.map(row => `| ${columns.map(([, key]) => row[key]).join(' | ')} |`),
            '',
            '## The race in numbers',
            '',
            ...story.filter(item => item.kind === 'stat').map(item => `- ${item.label}: ${item.text}`),
            '',
            '## Awards',
            '',
            ...(data.awards || []).map(award => `- **${award.title}:** ${award.who} (${award.detail})`),
            '',
            '## The feed after the flag',
            '',
            ...story.filter(item => item.kind !== 'stat').map(item => `- **${item.who}${item.handle ? ` (@${item.handle})` : ''}:** ${item.text}`),
            ''
        ].join('\n');
        download(`${file}.md`, 'text/markdown;charset=utf-8', text);
    }
    exportMenu?.addEventListener('click', event => {
        const item = event.target.closest('.export-item');
        if (item) {
            exportRace(item.dataset.export);
            showExportMenu(false);
        }
    });

    // ---- Fireworks and confetti, whatever the weather was, for as long as the page is open.
    // They come in waves: quiet spells with a rocket now and then, build-ups, and every so
    // often a big volley with a fresh shower of paper. Rockets come in all sizes. Nothing at
    // all for anyone who has asked for less motion, and nothing while the tab is out of sight. ----
    function celebrate() {
        const canvas = document.getElementById('celebration');
        if (!canvas || window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
            return;
        }
        const ctx = canvas.getContext('2d');
        const COLORS = ['#ff453a', '#ff9f0a', '#ffd60a', '#30d158', '#64d2ff', '#0a84ff', '#bf5af2', '#ff375f', '#ffffff'];
        const pick = list => list[Math.floor(Math.random() * list.length)];
        const between = (low, high) => low + Math.random() * (high - low);
        let width = 0, height = 0;
        function size() {
            const scale = Math.min(window.devicePixelRatio || 1, 2);
            width = window.innerWidth;
            height = window.innerHeight;
            canvas.width = width * scale;
            canvas.height = height * scale;
            ctx.setTransform(scale, 0, 0, scale, 0, 0);
        }
        size();
        window.addEventListener('resize', size);

        const sparks = [];       // firework sparks: fly out, fall, fade
        const confetti = [];     // paper: flutters down
        const MOST_SPARKS = 1400;
        function burst(big = between(0.55, 1.7)) {
            if (sparks.length > MOST_SPARKS) {
                return;
            }
            const x = width * between(0.08, 0.92), y = height * between(0.08, 0.55);
            const color = pick(COLORS), second = pick(COLORS);
            const count = Math.round(34 * big + Math.random() * 20);
            for (let i = 0; i < count; i += 1) {
                const angle = Math.PI * 2 * i / count + Math.random() * 0.2;
                const speed = (80 + Math.random() * 170) * big;
                sparks.push({ x, y, vx: Math.cos(angle) * speed, vy: Math.sin(angle) * speed, life: 1, fade: between(0.45, 1) / Math.sqrt(big),
                              size: 0.9 + big * 0.5, color: i % 3 ? color : second });
            }
        }
        function paper(count) {
            for (let i = 0; i < count && confetti.length < 420; i += 1) {
                confetti.push({ x: Math.random() * width, y: -20 - Math.random() * height * 0.6, vx: (Math.random() - 0.5) * 60,
                                vy: 70 + Math.random() * 110, w: 6 + Math.random() * 6, h: 3 + Math.random() * 5, turn: Math.random() * 6.3,
                                spin: (Math.random() - 0.5) * 9, sway: Math.random() * 6.3, color: pick(COLORS) });
            }
        }

        // The waves. Each has a gap between rockets and lasts a while; then another is drawn.
        const WAVES = [
            { name: 'quiet', gap: [1600, 4200], lasts: [6000, 14000], weight: 5 },
            { name: 'steady', gap: [700, 1500], lasts: [5000, 10000], weight: 4 },
            { name: 'building', gap: [220, 520], lasts: [2500, 5000], weight: 3 },
            { name: 'volley', gap: [70, 160], lasts: [900, 1500], weight: 2 }
        ];
        const draw = () => {
            let roll = Math.random() * WAVES.reduce((sum, wave) => sum + wave.weight, 0);
            return WAVES.find(wave => (roll -= wave.weight) < 0) || WAVES[0];
        };
        let wave = WAVES[3], waveEnds = 0, nextBurst = 0, last = 0;
        function begin(now, next) {
            wave = next;
            waveEnds = now + between(...wave.lasts);
            if (wave.name === 'volley') {
                paper(Math.round(between(90, 160)));        // a big one brings the paper down again
            }
        }

        function frame(now) {
            if (document.hidden) {
                last = 0;
                return;                                    // picked up again by visibilitychange
            }
            if (!last) {
                last = now;
                if (!waveEnds) {
                    begin(now, WAVES[3]);                   // it opens with a volley
                }
            }
            const dt = Math.min(0.05, (now - last) / 1000);
            last = now;
            if (now >= waveEnds) {
                begin(now, draw());
            }
            if (now >= nextBurst) {
                burst(wave.name === 'volley' ? between(0.9, 1.9) : undefined);
                nextBurst = now + between(...wave.gap);
            }
            ctx.clearRect(0, 0, width, height);
            ctx.globalCompositeOperation = 'lighter';
            for (let i = sparks.length - 1; i >= 0; i -= 1) {
                const spark = sparks[i];
                spark.life -= spark.fade * dt;
                if (spark.life <= 0) {
                    sparks.splice(i, 1);
                    continue;
                }
                spark.vx *= 1 - 1.6 * dt;
                spark.vy = spark.vy * (1 - 1.6 * dt) + 120 * dt;
                spark.x += spark.vx * dt;
                spark.y += spark.vy * dt;
                ctx.globalAlpha = Math.min(1, spark.life * 1.4);
                ctx.fillStyle = spark.color;
                ctx.beginPath();
                ctx.arc(spark.x, spark.y, spark.size * (0.5 + spark.life), 0, Math.PI * 2);
                ctx.fill();
            }
            ctx.globalCompositeOperation = 'source-over';
            for (let i = confetti.length - 1; i >= 0; i -= 1) {
                const piece = confetti[i];
                piece.sway += 2.4 * dt;
                piece.turn += piece.spin * dt;
                piece.x += (piece.vx + Math.sin(piece.sway) * 40) * dt;
                piece.y += piece.vy * dt;
                if (piece.y > height + 20) {
                    confetti.splice(i, 1);
                    continue;
                }
                ctx.globalAlpha = 0.9;
                ctx.fillStyle = piece.color;
                ctx.save();
                ctx.translate(piece.x, piece.y);
                ctx.rotate(piece.turn);
                ctx.scale(1, Math.cos(piece.sway * 1.7));       // the paper turns edge-on as it falls
                ctx.fillRect(-piece.w / 2, -piece.h / 2, piece.w, piece.h);
                ctx.restore();
            }
            ctx.globalAlpha = 1;
            requestAnimationFrame(frame);
        }
        document.addEventListener('visibilitychange', () => {
            if (!document.hidden) {
                requestAnimationFrame(frame);
            }
        });
        requestAnimationFrame(frame);
    }
}
