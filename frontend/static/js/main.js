// RaceSim 24: one script for every page. The body id picks which page to set up.

const PLAYER_NUMBERS = [2, 3];      // the two player cars, in player order
const LOW_TIRE = 15;                // percent: warn and pause auto-play at or below this
const LOW_FUEL = 10;                // percent
const AUTO_PLAY_DELAY_MS = 350;     // pause between laps while auto-play runs
const PROFILE_IMAGES = Array.from({ length: 12 }, (_, i) => `profile${i + 1}.png`);
const DEFAULT_LAP_TIME = 30.5;     // seconds, used on the map before any lap has run
const MAP_MIN_SPACING = 0.018;     // share of a lap: keeps close cars from hiding each other on the map

// Weather icons for the track widget, drawn inline so there is nothing to download
const SUN = '<circle cx="12" cy="12" r="4.5" fill="#FFD60A"/><path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8" stroke="#FFD60A" stroke-width="1.8" stroke-linecap="round"/>';
const CLOUD = '<path d="M7.5 19h9.5a4 4 0 0 0 .6-7.95A5.5 5.5 0 0 0 7 10.2 4.4 4.4 0 0 0 7.5 19z" fill="#fff"/>';
const MOON = '<path d="M15.5 3.5a8.5 8.5 0 1 0 5 15.4A7 7 0 0 1 15.5 3.5z" fill="#f2f4ff"/>';
const WEATHER = {
    'Sunny': { sky: 'sunny', icon: SUN },
    'Partly Cloudy': { sky: 'partly', icon: '<g transform="translate(-3 -4) scale(.85)">' + SUN + '</g>' + CLOUD },
    'Cloudy': { sky: 'cloudy', icon: CLOUD },
    'Rain': { sky: 'rain', icon: '<g transform="translate(0 -3)">' + CLOUD + '</g><path d="M9 19l-1 2.5M13 19l-1 2.5M17 19l-1 2.5" stroke="#64D2FF" stroke-width="1.8" stroke-linecap="round"/>' }
};

// Buttons brighten where the pointer is
document.addEventListener('pointermove', event => {
    const button = event.target.closest && event.target.closest('.btn');
    if (button) {
        const box = button.getBoundingClientRect();
        button.style.setProperty('--mx', `${event.clientX - box.left}px`);
        button.style.setProperty('--my', `${event.clientY - box.top}px`);
    }
}, { passive: true });

let environment = null;

document.addEventListener('DOMContentLoaded', () => {
    environment = createEnvironment();
    startStreaks();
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
// Environment
// The windows float in a place: the track you're racing at, as a
// photo behind everything. Each photo is drawn small once, which softens it for
// free, and stretched to fill the screen; a new one fades in over the old one.
// ---------------------------------------------------------------------------

function createEnvironment() {
    const holder = document.querySelector('.environment');
    const layers = [...document.querySelectorAll('.environment-photo')];
    const WIDTH = 480;                      // pixels across the photo is drawn at
    let front = 0;
    let wanted = null;
    let image = null;

    function paint(layer, photo) {
        layer.width = WIDTH;
        layer.height = Math.round(WIDTH * window.innerHeight / window.innerWidth);
        const ctx = layer.getContext('2d');
        // Cover the screen's shape, a little oversized so the soft edges stay off screen
        const scale = Math.max(layer.width / photo.width, layer.height / photo.height) * 1.04;
        const w = photo.width * scale;
        const h = photo.height * scale;
        ctx.filter = 'blur(1.5px)';
        ctx.drawImage(photo, (layer.width - w) / 2, (layer.height - h) / 2, w, h);
    }

    function show(url) {
        if (!holder || !url || url === wanted) {
            return;
        }
        wanted = url;
        const photo = new Image();
        photo.onload = () => {
            if (wanted !== url) {
                return;                     // a newer one was asked for meanwhile
            }
            image = photo;
            const back = layers[1 - front];
            paint(back, photo);
            back.classList.add('is-shown');
            layers[front].classList.remove('is-shown');
            front = 1 - front;
        };
        photo.src = url;
    }

    // Matches the light at the track: the dashboard passes the same grading as the track photo
    function grade(filter) {
        if (holder) {
            holder.style.filter = filter;
        }
    }

    let resizeTimer;
    window.addEventListener('resize', () => {
        clearTimeout(resizeTimer);
        resizeTimer = setTimeout(() => image && paint(layers[front], image), 200);
    });

    return { show, grade };
}

// ---------------------------------------------------------------------------
// Background streaks
// Streaks run along the inside wall of a cylinder around you, so they curve:
// level through the middle, bending up (above) or down (below) toward the edges.
// A point at angle a around the wall and height h lands on screen at
//   x = center + F * tan(a),   y = middle + h * R / cos(a)
// Every streak travels the same way, right to left, so it reads as speed. In
// perspective they look slow in the middle and fast at the edges, like scenery
// going past. They speed up while auto-play runs.
// ---------------------------------------------------------------------------

function startStreaks() {
    const canvas = document.getElementById('streaks');
    if (!canvas) {
        return;
    }
    const ctx = canvas.getContext('2d');
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const COUNT = 70;
    const MAX_ANGLE = 1.25;                 // radians either side of center, past the screen edges
    let width, height, centerX, centerY, focal, radius;

    function resize() {
        const ratio = Math.min(window.devicePixelRatio || 1, 2);
        width = window.innerWidth;
        height = window.innerHeight;
        canvas.width = Math.round(width * ratio);
        canvas.height = Math.round(height * ratio);
        ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
        centerX = width / 2;
        centerY = height / 2;
        focal = width * 0.32;
        radius = height * 0.42;
    }

    // New streaks enter just past the right edge; at the start they're spread everywhere
    function spawn(streak, anywhere) {
        streak.height = (Math.random() * 2 - 1) * 1.15;
        streak.depth = 0.35 + Math.random() * 0.65;     // dimmer, thinner, slower when far
        streak.length = 0.06 + Math.random() * 0.12;
        streak.angle = anywhere
            ? (Math.random() * 2 - 1) * MAX_ANGLE
            : MAX_ANGLE + Math.random() * 0.3;
    }

    function project(streak, angle) {
        return [
            centerX + focal * Math.tan(angle),
            centerY + streak.height * radius / Math.cos(angle)
        ];
    }

    const streaks = Array.from({ length: COUNT }, () => {
        const streak = {};
        spawn(streak, true);
        return streak;
    });

    function draw() {
        ctx.clearRect(0, 0, width, height);
        ctx.lineCap = 'round';
        streaks.forEach(streak => {
            const head = streak.angle;                      // leading end, on the left
            const tail = Math.min(MAX_ANGLE + 0.3, head + streak.length);
            if (head > MAX_ANGLE) {
                return;                                     // still off screen to the right
            }
            const [hx, hy] = project(streak, head);
            const [tx, ty] = project(streak, tail);
            const alpha = 0.45 * streak.depth;
            const gradient = ctx.createLinearGradient(tx, ty, hx, hy);
            gradient.addColorStop(0, 'rgba(225, 233, 255, 0)');
            gradient.addColorStop(1, `rgba(225, 233, 255, ${alpha})`);
            ctx.strokeStyle = gradient;
            ctx.lineWidth = (0.6 + 1.4 * streak.depth) / Math.cos(Math.min(Math.abs(head), Math.abs(tail)));

            ctx.beginPath();
            for (let i = 0; i <= 6; i++) {
                const [x, y] = project(streak, tail + (head - tail) * i / 6);
                if (i === 0) {
                    ctx.moveTo(x, y);
                } else {
                    ctx.lineTo(x, y);
                }
            }
            ctx.stroke();
        });
    }

    let last = performance.now();
    function frame(now) {
        const seconds = Math.min(0.05, (now - last) / 1000);
        last = now;
        const speed = document.body.classList.contains('racing') ? 0.9 : 0.28;
        streaks.forEach(streak => {
            streak.angle -= speed * seconds * streak.depth;
            if (streak.angle + streak.length < -MAX_ANGLE) {
                spawn(streak, false);
            }
        });
        draw();
        requestAnimationFrame(frame);
    }

    resize();
    window.addEventListener('resize', () => {
        resize();
        draw();
    });
    if (reduceMotion) {
        draw();
    } else {
        requestAnimationFrame(frame);
    }
}

// ---------------------------------------------------------------------------
// Rain on the track photo: thin streaks falling at different depths with a bit
// of wind, plus water beads on the glass, some sliding down. Runs only while it
// rains, on a canvas the size of the card.
// ---------------------------------------------------------------------------

function createRain(canvas) {
    const ctx = canvas.getContext('2d');
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const WIND = 0.16;                       // sideways drift per unit of fall
    let width = 0;
    let height = 0;
    let raining = false;
    let running = false;
    let last = 0;
    let drops = [];
    let beads = [];

    function resize() {
        const ratio = Math.min(window.devicePixelRatio || 1, 2);
        width = canvas.clientWidth;
        height = canvas.clientHeight;
        canvas.width = Math.round(width * ratio);
        canvas.height = Math.round(height * ratio);
        ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    }

    const newDrop = anywhere => {
        const depth = 0.3 + Math.random() * 0.7;
        return {
            x: Math.random() * (width + 40) - 20,
            y: anywhere ? Math.random() * height : -20 - Math.random() * 40,
            length: 6 + depth * 14,
            speed: 260 + depth * 520,
            depth
        };
    };

    const newBead = () => ({
        x: Math.random() * width,
        y: Math.random() * height,
        r: 1 + Math.random() * 2.6,
        slide: Math.random() < 0.35 ? 8 + Math.random() * 26 : 0
    });

    function seed() {
        drops = Array.from({ length: 80 }, () => newDrop(true));
        beads = Array.from({ length: 16 }, newBead);
    }

    function draw() {
        ctx.clearRect(0, 0, width, height);

        // Falling streaks: nearer drops are longer, brighter and faster
        ctx.lineCap = 'round';
        drops.forEach(drop => {
            ctx.strokeStyle = `rgba(214, 228, 255, ${(0.18 + 0.42 * drop.depth).toFixed(2)})`;
            ctx.lineWidth = 0.5 + 0.9 * drop.depth;
            ctx.beginPath();
            ctx.moveTo(drop.x, drop.y);
            ctx.lineTo(drop.x - drop.length * WIND, drop.y - drop.length);
            ctx.stroke();
        });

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
    }

    function frame(now) {
        if (!raining) {
            running = false;
            ctx.clearRect(0, 0, width, height);
            return;
        }
        const seconds = Math.min(0.05, (now - last) / 1000);
        last = now;
        drops.forEach((drop, i) => {
            drop.y += drop.speed * seconds;
            drop.x += drop.speed * seconds * WIND;
            if (drop.y - drop.length > height) {
                drops[i] = newDrop(false);
            }
        });
        beads.forEach((bead, i) => {
            bead.y += bead.slide * seconds;
            if (bead.y - bead.r > height || Math.random() < 0.002) {
                beads[i] = newBead();          // beads run off or dry up, new ones land
            }
        });
        draw();
        requestAnimationFrame(frame);
    }

    window.addEventListener('resize', () => {
        resize();
        seed();
    });

    return {
        set(on) {
            raining = on;
            if (!on || running) {
                return;
            }
            resize();
            seed();
            if (reduceMotion) {
                draw();
                return;
            }
            running = true;
            last = performance.now();
            requestAnimationFrame(frame);
        }
    };
}

// ---------------------------------------------------------------------------
// Scrolling text, like long song titles in Apple Music: text that doesn't fit
// pauses, glides left to show the rest, and loops. Text that fits stays still.
// ---------------------------------------------------------------------------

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

let marqueeResize;
window.addEventListener('resize', () => {
    clearTimeout(marqueeResize);
    marqueeResize = setTimeout(refitMarquees, 150);
});
if (document.fonts) {
    document.fonts.ready.then(refitMarquees);
}

// ---------------------------------------------------------------------------
// Seven-segment LED digits, drawn as shapes so they look like a real race clock.
// Unlit segments stay faintly visible behind the lit ones.
// ---------------------------------------------------------------------------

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
        a: across(top, left + gap, right - gap),
        b: down(right, top + gap, mid - gap),
        c: down(right, mid + gap, bottom - gap),
        d: across(bottom, left + gap, right - gap),
        e: down(left, mid + gap, bottom - gap),
        f: down(left, top + gap, mid - gap),
        g: across(mid, left + gap, right - gap)
    };
})();

// Builds the LED markup for a string of digits, colons and dashes
function segmentDisplay(text) {
    return [...text].map(char => {
        if (char === ':') {
            return '<svg class="seg-colon" viewBox="0 0 8 44"><rect x="2" y="12" width="4.4" height="4.4"/><rect x="2" y="27" width="4.4" height="4.4"/></svg>';
        }
        const lit = SEGMENT_DIGITS[char] || '';
        const shapes = Object.entries(SEGMENT_SHAPES)
            .map(([name, points]) => `<polygon class="${lit.includes(name) ? 'on' : 'off'}" points="${points}"/>`)
            .join('');
        return `<svg class="seg-digit" viewBox="0 0 24 44">${shapes}</svg>`;
    }).join('');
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

function profileUrl(image) {
    return `url('/static/images/profiles/${image}')`;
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
            columns.forEach((column, i) => column.render(row.cells[i], car, index + 1, context));
        });
    };
}

// Small DOM helper: el('span', 'class names', 'text')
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
                parts.push(el('span', delta > 0 ? 'pos-delta is-up' : 'pos-delta is-down', `${delta > 0 ? '▲' : '▼'}${Math.abs(delta)}`));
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
            const parts = [bar, el('span', 'driver-name', car.name)];
            (context.badges ? context.badges.get(car.number) || [] : []).forEach(kind => {
                parts.push(el('span', `row-badge badge-${kind}`, { pit: 'PIT', crash: 'CRASH', penalty: 'PEN' }[kind]));
            });
            cell.replaceChildren(...parts);
        }
    },
    gap: {
        numeric: true,
        render(cell, car, place, context) {
            if (place === 1) {
                cell.textContent = 'LEADER';
                cell.className = 'num timing is-green';
                return;
            }
            cell.textContent = `+${context.gapOf(car).toFixed(2)}`;
            // Within a second of the car ahead: a battle
            const battle = context.intervalOf && context.intervalOf(car) < 1;
            cell.className = `num timing${battle ? ' is-battle' : ''}`;
        }
    },
    lastLap: {
        numeric: true,
        render(cell, car, place, context) {
            cell.textContent = car.last_lap ? car.last_lap.toFixed(3) : '--.---';
            cell.className = `num timing ${lapColor(car, context.fastest)}`;
        }
    },
    total: {
        numeric: true,
        render(cell, car) {
            cell.textContent = car.total_race_time.toFixed(1);
            cell.className = 'num timing';
        }
    },
    tire: {
        numeric: true,
        render(cell, car) {
            cell.textContent = `${car.tire_life.toFixed(0)}%`;
            cell.className = `num timing ${healthClass(car.tire_life, 50, 25)}`;
        }
    },
    fuel: {
        numeric: true,
        render(cell, car) {
            cell.textContent = `${car.fuel_level.toFixed(0)}%`;
            cell.className = `num timing ${healthClass(car.fuel_level, 40, 15)}`;
        }
    }
};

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
// Globe on the setup page, the Earth floating as a
// volume: a satellite image of the planet (NASA's Blue Marble) drawn with WebGL,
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

function createGlobe(canvas, earthCanvas, hit, markers, onPick) {
    const ctx = canvas.getContext('2d');
    const earth = createEarth(earthCanvas);
    const rad = Math.PI / 180;
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const PLANET = 0.4 / 1.3;                // the planet's radius as a share of the canvas, which leaves room to zoom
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

    // A glass label beside a point
    function label(x, y, text) {
        ctx.font = `600 12px ${font}`;
        const width = ctx.measureText(text).width + 20;
        const lx = Math.min(size - width - 4, Math.max(4, x - width / 2));
        const ly = y - 34;
        ctx.shadowColor = 'rgba(0, 0, 0, 0.35)';
        ctx.shadowBlur = 10;
        ctx.fillStyle = 'rgba(28, 30, 40, 0.8)';
        ctx.beginPath();
        ctx.roundRect(lx, ly, width, 24, 12);
        ctx.fill();
        ctx.shadowColor = 'transparent';
        ctx.strokeStyle = 'rgba(255, 255, 255, 0.28)';
        ctx.lineWidth = 1;
        ctx.stroke();
        ctx.fillStyle = '#fff';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(text, lx + width / 2, ly + 12.5);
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

        // Pins: small white lights, the hovered one bigger; the chosen one is a marker
        pins = [];
        let chosen = null;
        markers.forEach(spot => {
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
                label(x, y + 8, spot.short);
            }
        });
        if (chosen) {
            const top = marker(chosen.x, chosen.y, now);
            label(chosen.x, top + 2, chosen.spot.short);
        }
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
        if (!drag) {
            return;
        }
        if (drag.moved < 5) {
            velocity = 0;
            const id = pinAt(event);
            if (id) {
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
            zoom = Math.max(0.85, Math.min(1.45, zoom * Math.exp(-event.deltaY * 0.01)));
            sizeHit();
        } else {
            target = null;
            velocity = 0;
            view.lon = wrap(view.lon + (event.deltaX + event.deltaY) * 0.35 / (radius() * rad));
        }
        restUntil = performance.now() + 4000;
    }, { passive: false });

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
        focus(id) {
            const spot = markers.find(m => m.id === id);
            if (spot) {
                spinning = false;
                selected = id;
                velocity = 0;
                // face the track, tilted a touch so it sits just below the middle
                target = { lat: Math.max(-60, Math.min(60, spot.lat + 8)), lon: spot.lon };
            }
        }
    };
}

// ---------------------------------------------------------------------------
// Setup page (setup.html)
// ---------------------------------------------------------------------------

function initializeSetupPage() {
    const players = [1, 2].map(n => ({
        picture: document.getElementById(`player${n}-picture`),
        name: document.getElementById(`player${n}-name`),
        shuffle: document.getElementById(`player${n}-shuffle`),
        imageIndex: Math.floor(Math.random() * PROFILE_IMAGES.length)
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
    }

    // Clicking a picture cycles through the profile images
    players.forEach(player => {
        player.picture.style.backgroundImage = profileUrl(PROFILE_IMAGES[player.imageIndex]);
        player.picture.addEventListener('click', () => {
            player.imageIndex = (player.imageIndex + 1) % PROFILE_IMAGES.length;
            player.picture.style.backgroundImage = profileUrl(PROFILE_IMAGES[player.imageIndex]);
        });
        player.shuffle.addEventListener('click', () => {
            player.name.value = '';
            suggestName(player);
        });
        player.name.addEventListener('keydown', event => {
            if (event.key === 'Enter') {
                startRace();
            }
        });
    });

    // Track picker: one choice at a time, remembered for next time. The globe
    // spins on Random and turns to show where a chosen track is.
    const trackOptions = [...document.querySelectorAll('.track-option')];
    const globe = createGlobe(document.getElementById('globe'), document.getElementById('globe-earth'),
        document.getElementById('globe-hit'), trackOptions
            .filter(option => option.dataset.lat)
            .map(option => ({ id: option.dataset.track, short: option.dataset.short, lat: Number(option.dataset.lat), lon: Number(option.dataset.lon) })),
        id => chooseTrack(id));
    let chosenTrack = localStorage.getItem('track') || 'random';
    // On Random the environment cycles through every track
    const photos = trackOptions.map(option => option.dataset.photo).filter(Boolean);
    let environmentTimer = null;
    let cycleIndex = Math.floor(Math.random() * photos.length);
    function cycleEnvironment() {
        cycleIndex = (cycleIndex + 1) % photos.length;
        environment.show(photos[cycleIndex]);
    }

    function chooseTrack(id) {
        if (!trackOptions.some(option => option.dataset.track === id)) {
            id = 'random';
        }
        chosenTrack = id;
        trackOptions.forEach(option => option.setAttribute('aria-checked', String(option.dataset.track === id)));
        const option = trackOptions.find(o => o.dataset.track === id);
        clearInterval(environmentTimer);
        if (id === 'random') {
            cycleEnvironment();
            environmentTimer = setInterval(cycleEnvironment, 8000);
            globe.spin();
            document.getElementById('globe-series').textContent = 'World';
            setMarquee(document.getElementById('globe-name'), 'Random track');
            document.getElementById('globe-place').textContent = 'Anywhere in the world';
        } else {
            globe.focus(id);
            environment.show(option.dataset.photo);
            document.getElementById('globe-series').textContent = option.dataset.series;
            setMarquee(document.getElementById('globe-name'), option.dataset.name);
            document.getElementById('globe-place').textContent = option.dataset.place;
        }
    }
    trackOptions.forEach(option => option.addEventListener('click', () => chooseTrack(option.dataset.track)));
    document.querySelectorAll('.track-option-place').forEach(place => setMarquee(place, place.textContent.trim()));
    chooseTrack(chosenTrack);

    players.forEach(suggestName);

    async function startRace() {
        players.forEach((player, i) => {
            localStorage.setItem(`player${i + 1}Picture`, PROFILE_IMAGES[player.imageIndex]);
        });
        localStorage.setItem('track', chosenTrack);

        try {
            const data = await postJSON('/initialize_race', {
                player1_name: nameOf(players[0]),
                player2_name: nameOf(players[1]),
                track: chosenTrack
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
    const title = document.getElementById('standings-title');
    const feed = document.getElementById('race-feed');
    const autoPlayButton = document.getElementById('autoplay-button');

    const fillStandings = createStandings(document.getElementById('standings-table-body'), [
        COLUMNS.position, COLUMNS.car, COLUMNS.driver, COLUMNS.gap, COLUMNS.lastLap, COLUMNS.tire, COLUMNS.fuel
    ]);

    // Places gained or lost on the last lap (or laps) run, shown as arrows
    const lastPlaces = new Map();
    let deltas = new Map();
    let deltasForLap = null;

    // One entry per player car card on the right
    const playerCards = PLAYER_NUMBERS.map((number, i) => {
        const slot = i + 1;
        return {
            number,
            title: document.getElementById(`car-${slot}-title`),
            tireBar: document.getElementById(`player-car-${slot}-tire-bar`),
            tireText: document.getElementById(`player-car-${slot}-tire`),
            fuelBar: document.getElementById(`player-car-${slot}-fuel-bar`),
            fuelText: document.getElementById(`player-car-${slot}-fuel`),
            radios: document.querySelectorAll(`input[name="strategy${slot}"]`),
            strategy: document.getElementById(`player-car-${slot}-strategy`),
            pitButton: document.getElementById(`player-car-${slot}-pit`),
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
        title.textContent = `Lap ${Math.min(data.lap, data.lap_count)} of ${data.lap_count}`;

        if (data.lap !== deltasForLap) {
            deltas = new Map();
            data.cars.forEach((car, index) => {
                if (lastPlaces.has(car.number)) {
                    deltas.set(car.number, lastPlaces.get(car.number) - (index + 1));
                }
                lastPlaces.set(car.number, index + 1);
            });
            deltasForLap = data.lap;
        }

        // Badges for what happened to each car on the lap just run
        const badges = new Map();
        (data.events || []).filter(event => event.car !== null && event.lap === data.lap - 1
            && ['pit', 'crash', 'penalty'].includes(event.kind)).forEach(event => {
            badges.set(event.car, [...(badges.get(event.car) || []), event.kind]);
        });

        fillStandings(data.cars, { ...timingContext(data.cars), fastest: data.fastest_lap, deltas, badges });
        renderPlayerCards(data.cars);
        renderFeed(data.events || []);
        if (data.track) {
            renderTrack(data.track);
            renderScene(data);
            renderMap(data);
        }
        renderLog(data);
        renderBrief(data);
    }

    // ---- Track and weather widget ----

    let shownTrackId = null;

    function renderTrack(track) {
        if (track.id === shownTrackId) {
            return;
        }
        shownTrackId = track.id;

        const weather = track.weather;
        const look = WEATHER[weather.condition] || WEATHER['Sunny'];
        document.getElementById('weather-widget').dataset.sky = look.sky;
        setMarquee(document.getElementById('track-name'), track.name);
        document.getElementById('track-location').textContent = track.location;
        document.getElementById('weather-temp').textContent = `${weather.temperature}°`;
        document.getElementById('weather-range').textContent = `H:${weather.high}° L:${weather.low}°`;
        document.getElementById('scene-photo').src = `/static/${track.photo}`;
        environment.show(`/static/${track.photo}`);
        shownPhase = null;

        setUpMap(track);
    }

    // ---- Track scene and race clock ----
    // The race has a local start time; the clock at the track moves on with the
    // leader's time on track, so a late start runs through sunset into the night.
    // The track photo is graded to match: daylight, sunset, night with floodlights, rain.

    const SKY = [   // hour, sky top, sky bottom
        [0, '#070b1d', '#1b2340'], [5, '#0d1430', '#2b3553'], [6, '#3d3b6e', '#f4a582'],
        [7, '#4a78c8', '#ffd6a5'], [9, '#2f80ed', '#9fd3f7'], [13, '#2b74d9', '#8ccaf3'],
        [16.5, '#3567c4', '#a8c9e8'], [18, '#5b5ea6', '#f7b267'], [19.2, '#3b2c5e', '#f4845f'],
        [20.2, '#1c1d3f', '#7a3e65'], [21.2, '#0a0f24', '#1d2445'], [24, '#070b1d', '#1b2340']
    ];
    const GREY = { 'Sunny': 0, 'Partly Cloudy': 0.12, 'Cloudy': 0.45, 'Rain': 0.6 };
    const sceneCard = document.getElementById('weather-widget');
    const rain = createRain(document.getElementById('scene-rain'));
    let shownPhase = null;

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
        const light = daylight(hour);
        const grey = GREY[weather.condition] || 0;

        // Grade the photo: darker and bluer toward night with floodlights, warm at sunset,
        // washed out under cloud and rain
        const phaseNow = phaseOf(hour);
        const [top] = skyAt(hour).map(color => mix(color, [107, 119, 133], grey * (0.4 + 0.6 * light)));
        const warm = phaseNow === 'Sunset' || phaseNow === 'Dawn' ? 0.5 : phaseNow === 'Dusk' ? 0.35 : 0.18;
        const photoFilter = `saturate(${(1 - grey * 0.55).toFixed(2)}) brightness(${(0.55 + 0.45 * light).toFixed(2)}) contrast(${(1 + 0.08 * (1 - light)).toFixed(2)})`;
        sceneCard.style.setProperty('--photo-filter', photoFilter);
        environment.grade(photoFilter);
        sceneCard.style.setProperty('--tint', rgb(top));
        sceneCard.style.setProperty('--tint-opacity', warm.toFixed(2));
        sceneCard.style.setProperty('--night-opacity', ((1 - light) * 0.55).toFixed(2));
        sceneCard.style.setProperty('--glow-opacity', ((1 - light) * 0.6).toFixed(2));
        sceneCard.classList.toggle('is-raining', weather.condition === 'Rain');
        rain.set(weather.condition === 'Rain');

        // Text that changes with the time of day: a clear night shows a moon
        const phase = phaseOf(hour);
        if (phase !== shownPhase) {
            shownPhase = phase;
            const night = light < 0.3;
            const look = WEATHER[weather.condition] || WEATHER['Sunny'];
            const icon = !night ? look.icon
                : weather.condition === 'Sunny' ? MOON
                : weather.condition === 'Partly Cloudy' ? '<g transform="translate(-3 -4) scale(.85)">' + MOON + '</g>' + CLOUD
                : look.icon;
            const label = night && weather.condition === 'Sunny' ? 'Clear' : weather.condition;
            document.getElementById('weather-icon').innerHTML = `<svg viewBox="0 0 24 24">${icon}</svg>`;
            document.getElementById('weather-condition').textContent = `${label} · Track ${weather.surface.toLowerCase()}`;
            document.getElementById('clock-phase').dataset.phase = phase;
            document.getElementById('clock-phase-name').textContent = phase;
            document.getElementById('clock-phase-icon').innerHTML = night ? MOON : SUN;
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
    const MAP_LAP_SECONDS = 16;       // how long the field takes to cruise one lap on the map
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
        phase: 0,               // laps the field has cruised
        flag: 'green',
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
        sizeMap();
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
                 scale: map.width / (map.box.size * 0.62), ax: map.width / 2, ay: map.height * 0.72, follow: 1 };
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

        // The field cruises on round the lap (slower under yellow), and gaps glide to their new size
        const pace = mapStill || map.flag === 'checkered' ? 0
            : map.flag === 'yellow' ? 0.5
            : document.body.classList.contains('racing') ? 1.6 : 1;
        map.phase += dt * pace / MAP_LAP_SECONDS;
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
        map.cars.forEach((car, number) => {
            const laps = map.phase - car.behind;
            const [x, y] = onTrack(laps);
            const [px, py, z, shrink] = project(x, y);
            if (z > near) {
                cars.push({ car, number, laps, x, y, px, py, z, shrink });
            }
        });
        cars.sort((a, b) => (a.car.slot ? 1 : 0) - (b.car.slot ? 1 : 0) || b.z - a.z);
        const flatten = Math.cos(camera.tilt);

        cars.forEach(({ car, number, laps, x, y, px, py, shrink }) => {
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
            context.font = `800 ${10.5 * tag}px ${mapFont}`;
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
        fade.addColorStop(0.1 + 0.32 * camera.follow, '#000');
        fade.addColorStop(0.92, '#000');
        fade.addColorStop(1, 'rgba(0, 0, 0, 0.35)');
        context.fillStyle = fade;
        context.fillRect(0, 0, map.width, map.height);
        context.globalCompositeOperation = 'source-over';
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
        ['place', 'name', 'gap', 'time'].forEach(part => {
            entry[part] = document.createElement('span');
            entry[part].className = `pit-player-${part}`;
        });
        item.append(entry.place, entry.name, entry.gap, entry.time);
        mapLegend.appendChild(item);
        legendEntries.set(car.number, entry);
        return entry;
    }

    function renderMap(data) {
        if (!map.points.length || data.cars.length === 0) {
            return;
        }
        const lapsRun = data.lap - 1;
        const lapTime = lapsRun > 0 ? data.cars[0].total_race_time / lapsRun : DEFAULT_LAP_TIME;

        // Gap to the leader from total race time, which is right even before the first lap
        const leaderTime = data.cars[0].total_race_time;
        const gapOf = car => car.total_race_time - leaderTime;

        // How many laps each car is behind the leader. Cars are in race order, so each one
        // sits at least a little behind the car ahead; the map glides them there.
        map.flag = data.flag;
        let previous = -Infinity;
        data.cars.forEach((car, index) => {
            const behind = Math.max(gapOf(car) / lapTime, previous + MAP_MIN_SPACING);
            previous = behind;
            const shown = map.cars.get(car.number);
            if (shown) {
                shown.target = behind;
                shown.leader = index === 0;
            } else {
                map.cars.set(car.number, { behind, target: behind, leader: index === 0, slot: isPlayer(car) ? car.ai_or_player : 0 });
            }
        });

        // Left: flag, lap, leader, fastest lap
        const flag = document.getElementById('pit-flag');
        flag.dataset.flag = data.flag;
        flag.textContent = { green: 'Green', yellow: 'Yellow', checkered: 'Finish' }[data.flag] || data.flag;
        document.getElementById('pit-lap').textContent = Math.min(data.lap, data.lap_count);
        document.getElementById('pit-lap-total').textContent = data.lap_count;
        setMarquee(document.getElementById('map-leader'), data.cars[0].name);
        const fastest = data.fastest_lap;
        document.getElementById('pit-fastest-time').textContent = fastest ? fastest.time.toFixed(3) : '--.---';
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
                entry.gap.textContent = place === 1 ? 'Leader' : `+${gapOf(car).toFixed(2)}`;
                entry.time.textContent = car.last_lap ? car.last_lap.toFixed(3) : '--.---';
                entry.time.className = `pit-player-time lap-time ${lapColor(car, fastest)}`;
            });
    }

    function renderPlayerCards(cars) {
        playerCards.forEach(card => {
            const car = cars.find(c => c.number === card.number);
            if (!car) {
                return;
            }
            card.car = car;
            setMarquee(card.title, `#${car.number} ${car.name}`);
            setMeter(card.tireBar, card.tireText, car.tire_life, LOW_TIRE);
            setMeter(card.fuelBar, card.fuelText, car.fuel_level, LOW_FUEL);
            card.radios.forEach(radio => {
                radio.checked = Number(radio.value) === car.push_tire;
                radio.disabled = Boolean(car.auto_strategy);
            });
            card.strategy.classList.toggle('is-auto', Boolean(car.auto_strategy));
        });
    }

    function setMeter(bar, text, value, low) {
        const percent = Math.max(0, Math.min(100, value));
        bar.style.width = `${percent}%`;
        bar.classList.toggle('is-low', value <= low);
        text.textContent = `${value.toFixed(0)}%`;
    }

    // Shows everything that happened on the most recent lap with news, e.g. "Lap 84: CHA crashed · An pitted"
    function renderFeed(allEvents) {
        feed.classList.toggle('is-alert', Boolean(feedAlert));
        const events = allEvents.filter(event => event.kind !== 'radio');   // radio lives in the Log

        const nodes = [];
        if (feedAlert) {
            nodes.push(document.createTextNode(feedAlert));
        } else if (events.length) {
            const lap = events[events.length - 1].lap;
            nodes.push(document.createTextNode(`Lap ${lap}: `));
            events.filter(event => event.lap === lap).forEach((event, i) => {
                if (i > 0) {
                    nodes.push(document.createTextNode(' · '));
                }
                const span = document.createElement('span');
                span.textContent = event.text;
                if (event.player) {
                    span.className = 'is-player';
                }
                nodes.push(span);
            });
        }
        setMarquee(feed, nodes);

        // Hovering the feed shows the recent history
        feed.title = events.slice(-10).reverse().map(event => `Lap ${event.lap}: ${event.text}`).join('\n');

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
    const tabs = [...document.querySelectorAll('.tab')];
    let activeTab = 'play';

    // Log and Brief take the same height as the two player cards
    function measurePanels() {
        if (!playPanel.hidden && playPanel.offsetHeight) {
            rightSide.style.setProperty('--panel-height', `${playPanel.offsetHeight}px`);
        }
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
        }
    }

    tabs.forEach(tab => tab.addEventListener('click', () => showTab(tab.dataset.tab)));
    window.addEventListener('resize', measurePanels);

    // ---- Race log ----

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
        if (activeTab !== 'log' || (!force && events.length === loggedCount)) {
            return;
        }
        loggedCount = events.length;
        const slots = new Map(data.cars.map(car => [car.number, car.ai_or_player]));
        const carsByNumber = new Map(data.cars.map(car => [car.number, car]));
        // Newest lap first, but within a lap in the order things were said, so conversations read top to bottom
        const shown = events
            .map((event, index) => ({ event, index }))
            .filter(({ event }) => logFilter === 'all' || event.player)
            .sort((a, b) => b.event.lap - a.event.lap || a.index - b.index)
            .map(({ event }) => event);

        raceLog.replaceChildren(...shown.map(event => {
            const item = el('li', `log-item kind-${event.kind}`);
            if (event.player) {
                item.classList.add('is-player', `player-${slots.get(event.car)}`);
            }
            if (event.kind === 'radio') {
                item.classList.add(`mood-${event.mood}`);
                const text = el('span', 'log-text');
                const speaker = el('span', 'radio-speaker', event.speaker);
                const car = carsByNumber.get(event.car);
                if (car) {
                    speaker.style.setProperty('--team', teamColor(car));
                }
                text.append(el('span', event.engineer ? 'radio-tag is-engineer' : 'radio-tag', event.engineer ? 'Eng' : 'Radio'), speaker, el('span', 'radio-quote', `“${event.text}”`));
                item.append(el('span', 'log-lap', `L${event.lap}`), el('span', 'log-dot'), text);
                return item;
            }
            item.append(el('span', 'log-lap', `L${event.lap}`), el('span', 'log-dot'), el('span', 'log-text', event.text));
            return item;
        }));
        if (!shown.length) {
            raceLog.append(el('li', 'log-empty', logFilter === 'all' ? 'Nothing yet.' : 'Nothing about your cars yet.'));
        }
    }

    // ---- Race brief ----

    const brief = document.getElementById('race-brief');

    function briefRow(label, value, valueClass = '') {
        const row = el('div', 'brief-row');
        row.append(el('span', 'brief-label', label));
        const cell = el('span', `brief-value ${valueClass}`);
        (Array.isArray(value) ? value : [value]).forEach(part => cell.append(part));
        row.append(cell);
        return row;
    }

    function renderBrief(data) {
        if (activeTab !== 'brief' || !data.track) {
            return;
        }
        const lapsToGo = Math.max(0, data.lap_count - data.lap + 1);
        const fastest = data.fastest_lap;
        const events = data.events || [];
        const weather = data.track.weather;
        const flag = el('span', 'flag-chip', { green: 'Green', yellow: 'Yellow', checkered: 'Finish' }[data.flag] || data.flag);
        flag.dataset.flag = data.flag;

        const race = el('section', 'brief-section');
        race.append(
            el('h3', 'brief-heading', 'Race'),
            briefRow('Track', `${data.track.short} · ${data.track.series}`),
            briefRow('Weather', `${weather.condition}, ${weather.temperature}° · ${weather.surface}`, weather.surface === 'Wet' ? 'is-cyan' : ''),
            briefRow('Lap', `${Math.min(data.lap, data.lap_count)} / ${data.lap_count} · ${lapsToGo} to go`),
            briefRow('Track time', `${document.getElementById('clock-time').dataset.time || '--:--'} · ${document.getElementById('clock-phase').textContent}`, 'is-yellow'),
            briefRow('Flag', flag),
            briefRow('Leader', data.cars[0].name),
            briefRow('Fastest lap', fastest ? `${fastest.time.toFixed(3)} · ${fastest.name}` : '--', fastest ? 'is-purple' : ''),
            briefRow('Crashes', String(events.filter(event => event.kind === 'crash').length), 'is-red'),
            briefRow('Pit stops', String(events.filter(event => event.kind === 'pit' || event.kind === 'penalty').length), 'is-blue')
        );

        const sections = [race];
        const { gapOf } = timingContext(data.cars);
        data.cars
            .map((car, index) => ({ car, place: index + 1 }))
            .filter(({ car }) => isPlayer(car))
            .sort((a, b) => a.car.ai_or_player - b.car.ai_or_player)
            .forEach(({ car, place }) => {
                const onBoard = Math.min(car.tire_laps, car.fuel_laps);
                const stopsNeeded = onBoard >= lapsToGo ? 0 : Math.ceil((lapsToGo - onBoard) / Math.max(1, car.stint_laps));
                const plan = stopsNeeded === 0
                    ? ['Can finish without stopping', 'is-green']
                    : [`Stop in ~${onBoard} laps · ${stopsNeeded} more stop${stopsNeeded > 1 ? 's' : ''}`, onBoard <= 3 ? 'is-red' : 'is-yellow'];

                const section = el('section', `brief-section player-${car.ai_or_player}`);
                const heading = el('h3', 'brief-heading brief-player');
                heading.append(el('span', 'brief-place', `P${place}`), el('span', 'brief-name', car.name));
                section.append(
                    heading,
                    briefRow('Gap', place === 1 ? 'Leader' : `+${gapOf(car).toFixed(2)}`, place === 1 ? 'is-green' : ''),
                    briefRow('Stops made', String(car.stops), 'is-blue'),
                    briefRow('Best lap', car.best_lap ? car.best_lap.toFixed(3) : '--', 'is-green'),
                    briefRow('Last lap', car.last_lap ? car.last_lap.toFixed(3) : '--', lapColor(car, fastest)),
                    briefRow('Push', `Level ${car.push_tire}`),
                    briefRow('Tires', `${car.tire_life.toFixed(0)}% · ~${car.tire_laps} laps`, healthClass(car.tire_life, 50, 25)),
                    briefRow('Fuel', `${car.fuel_level.toFixed(0)}% · ~${car.fuel_laps} laps`, healthClass(car.fuel_level, 40, 15)),
                    briefRow('Plan', plan[0], plan[1])
                );
                sections.push(section);
            });

        const auto = el('section', 'brief-section');
        auto.append(
            briefRow('Auto-pit', autoPit ? 'On' : 'Off', autoPit ? 'is-green' : ''),
            briefRow('Auto-strategy', autoStrategy ? 'On' : 'Off', autoStrategy ? 'is-green' : '')
        );
        sections.push(auto);

        brief.replaceChildren(...sections);
    }

    // ---- Server calls ----

    async function refresh() {
        try {
            const data = await getJSON('/api/race');
            raceData = data;
            if (data.finished) {
                stopAutoPlay();
                window.location.href = '/end';
            } else {
                render(data);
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
    let autoPit = localStorage.getItem('autoPit') === 'true';
    let pendingLow = [];
    const autoPitButton = document.getElementById('autopit-button');
    const pauseToast = document.getElementById('pause-toast');

    let autoStrategy = localStorage.getItem('autoStrategy') === 'true';
    const autoStrategyButton = document.getElementById('autostrategy-button');

    function showAutoStrategy() {
        autoStrategyButton.setAttribute('aria-pressed', String(autoStrategy));
        autoStrategyButton.textContent = autoStrategy ? 'Auto-strategy on' : 'Auto-strategy';
    }

    // The server holds the setting per car; bring it in line with the switch
    async function syncAutoStrategy() {
        const cars = raceData ? raceData.cars.filter(isPlayer) : [];
        if (cars.some(car => Boolean(car.auto_strategy) !== autoStrategy)) {
            await postJSON('/api/race/auto_strategy', { enabled: autoStrategy });
            await refresh();
        }
    }

    function showAutoPit() {
        autoPitButton.setAttribute('aria-pressed', String(autoPit));
        autoPitButton.textContent = autoPit ? 'Auto-pit on' : 'Auto-pit';
    }

    function startAutoPlay() {
        hidePause();
        autoPlaying = true;
        autoPlayButton.setAttribute('aria-pressed', 'true');
        autoPlayButton.textContent = '\u275A\u275A Pause';
        document.body.classList.add('racing');
        autoPlayStep();
    }

    function stopAutoPlay() {
        autoPlaying = false;
        clearTimeout(autoPlayTimer);
        autoPlayButton.setAttribute('aria-pressed', 'false');
        autoPlayButton.textContent = '\u25B6 Auto Play';
        document.body.classList.remove('racing');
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
        if (low.length && autoPit) {
            await pitCars(low);
        } else if (low.length) {
            stopAutoPlay();
            showPause(low);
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
            if (!car) {
                return;
            }
            const canFinish = Math.min(car.tire_laps, car.fuel_laps) >= lapsToGo;
            [['tire', car.tire_life, LOW_TIRE, 'tires'], ['fuel', car.fuel_level, LOW_FUEL, 'fuel']]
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

    // ---- Other controls ----

    function skipToFinalLap() {
        if (raceData && raceData.lap < raceData.lap_count) {
            advanceLap(raceData.lap_count - raceData.lap);
        }
    }

    function exportStandings() {
        if (!raceData || raceData.cars.length === 0) {
            return;
        }
        const quote = value => `"${String(value).replace(/"/g, '""')}"`;
        const rows = [['Position', 'Car #', 'Driver', 'To Leader', 'Total', 'Tire %', 'Fuel %']];
        raceData.cars.forEach((car, index) => {
            rows.push([
                index + 1,
                car.number,
                car.name,
                car.to_leader.toFixed(2),
                car.total_race_time.toFixed(2),
                car.tire_life.toFixed(2),
                car.fuel_level.toFixed(2)
            ]);
        });
        const csv = rows.map(row => row.map(quote).join(',')).join('\n');
        const link = document.createElement('a');
        link.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }));
        link.download = `standings-lap-${raceData.lap}.csv`;
        link.click();
        URL.revokeObjectURL(link.href);
    }

    // ---- Wire up ----

    autoPlayButton.addEventListener('click', () => (autoPlaying ? stopAutoPlay() : startAutoPlay()));
    autoStrategyButton.addEventListener('click', async () => {
        autoStrategy = !autoStrategy;
        localStorage.setItem('autoStrategy', String(autoStrategy));
        showAutoStrategy();
        await syncAutoStrategy();
    });
    autoPitButton.addEventListener('click', () => {
        autoPit = !autoPit;
        localStorage.setItem('autoPit', String(autoPit));
        showAutoPit();
        if (raceData) {
            renderBrief(raceData);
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
    document.getElementById('export-button').addEventListener('click', exportStandings);
    document.getElementById('reset-button').addEventListener('click', manual(resetAndGoToSetup));

    // About swaps the menu buttons for the about text, inside the same window
    const aboutButton = document.getElementById('about-button');
    const aboutPanel = document.getElementById('about-panel');
    const menuPanel = document.getElementById('menu-panel');
    function showAbout(open) {
        aboutPanel.hidden = !open;
        menuPanel.hidden = open;
        aboutButton.setAttribute('aria-expanded', String(open));
        (open ? document.getElementById('about-back-button') : aboutButton).focus({ preventScroll: true });
    }
    aboutButton.addEventListener('click', () => showAbout(true));
    document.getElementById('about-back-button').addEventListener('click', () => showAbout(false));

    playerCards.forEach((card, i) => {
        const image = localStorage.getItem(`player${i + 1}Picture`) || PROFILE_IMAGES[i];
        card.avatar.style.backgroundImage = profileUrl(image);
        card.pitButton.addEventListener('click', () => pit(card));
        card.radios.forEach(radio => radio.addEventListener('change', () => setStrategy(card, radio.value)));
    });

    showAutoPit();
    showAutoStrategy();
    measurePanels();
    if (document.fonts) {
        document.fonts.ready.then(measurePanels);
    }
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
        COLUMNS.position, COLUMNS.car, COLUMNS.driver, COLUMNS.gap, COLUMNS.total
    ]);

    document.getElementById('reset-button-2').addEventListener('click', resetAndGoToSetup);

    // Players keep the picture they chose; each AI driver always gets the same one
    function pictureFor(car) {
        if (isPlayer(car)) {
            return localStorage.getItem(`player${car.ai_or_player}Picture`) || PROFILE_IMAGES[car.ai_or_player - 1];
        }
        return PROFILE_IMAGES[(car.number * 7) % PROFILE_IMAGES.length];
    }

    // Podium: second, first, third from left to right, like the real thing
    function renderPodium(cars, gapOf) {
        const podium = document.getElementById('podium');
        const spots = [1, 0, 2].filter(index => cars[index]).map(index => {
            const car = cars[index];
            const place = index + 1;
            const spot = el('div', `podium-spot place-${place}${isPlayer(car) ? ` is-player player-${car.ai_or_player}` : ''}`);
            spot.style.animationDelay = `${[0.35, 0.15, 0.55][index]}s`;

            const avatar = el('div', 'podium-avatar');
            avatar.style.backgroundImage = profileUrl(pictureFor(car));
            const name = el('p', 'podium-name');
            const number = el('p', 'podium-car', `#${car.number}${isPlayer(car) ? ' · You' : ''}`);
            const time = el('p', 'podium-time', place === 1 ? car.total_race_time.toFixed(1) : `+${gapOf(car).toFixed(2)}`);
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
            if (data.track) {
                environment.show(`/static/${data.track.photo}`);
            }
            const context = { ...timingContext(data.cars), fastest: data.fastest_lap };
            fillStandings(data.cars, context);
            renderPodium(data.cars, context.gapOf);

            // The winner's words crossing the line
            const winner = data.cars[0];
            if (winner && data.winner_quote) {
                document.getElementById('winner-quote-text').textContent = `“${data.winner_quote}”`;
                document.getElementById('winner-quote-by').textContent = `${winner.name}, race winner`;
                document.getElementById('winner-quote').hidden = false;
            }

            // e.g. "An finished P3 · Michael finished P10", in player order
            document.getElementById('player-finishes').textContent = data.cars
                .map((car, index) => ({ car, position: index + 1 }))
                .filter(({ car }) => isPlayer(car))
                .sort((a, b) => a.car.ai_or_player - b.car.ai_or_player)
                .map(({ car, position }) => `${car.name} finished P${position}`)
                .join(' · ');
        })
        .catch(error => console.error('Error fetching race data:', error));
}
