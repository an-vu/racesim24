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

document.addEventListener('DOMContentLoaded', () => {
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
// Globe on the setup page, a floating volume: a planet with
// a deep ocean, soft pearl continents, light from the top left, a rim of light and
// an atmosphere glow. It spins while the track is Random and turns to face a
// chosen track, whose pin gets a glass label.
//
// Orthographic projection: a point at latitude p, longitude l, with the view
// centred on (p0, l0), lands at
//   x = R cos p sin(l - l0),   y = R (cos p0 sin p - sin p0 cos p cos(l - l0))
// and faces us when sin p0 sin p + cos p0 cos p cos(l - l0) > 0. Points round
// the back are pushed onto the edge, which closes continents along the horizon.
// ---------------------------------------------------------------------------

function createGlobe(canvas, markers) {
    const ctx = canvas.getContext('2d');
    const rad = Math.PI / 180;
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let land = [];                           // rings of [sinLat, cosLat, lon] triples
    let size = 0;
    let view = { lat: 18, lon: -40 };        // where the globe is pointing now (degrees)
    let target = null;                       // where it's turning to, or null to spin
    let selected = null;
    let last = performance.now();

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

    function resize() {
        const ratio = Math.min(window.devicePixelRatio || 1, 2);
        size = canvas.clientWidth;
        canvas.width = Math.round(size * ratio);
        canvas.height = Math.round(size * ratio);
        ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    }

    function draw(now) {
        const c = size / 2;
        const r = size * 0.4;
        const lat0 = view.lat * rad;
        const lon0 = view.lon * rad;
        const sinLat0 = Math.sin(lat0);
        const cosLat0 = Math.cos(lat0);
        const lightX = c - r * 0.45;
        const lightY = c - r * 0.5;
        ctx.clearRect(0, 0, size, size);

        // Atmosphere glow around the planet
        const halo = ctx.createRadialGradient(c, c, r * 0.96, c, c, r * 1.22);
        halo.addColorStop(0, 'rgba(120, 190, 255, 0.45)');
        halo.addColorStop(0.35, 'rgba(120, 190, 255, 0.14)');
        halo.addColorStop(1, 'rgba(120, 190, 255, 0)');
        ctx.fillStyle = halo;
        ctx.beginPath();
        ctx.arc(c, c, r * 1.22, 0, Math.PI * 2);
        ctx.fill();

        ctx.save();
        ctx.beginPath();
        ctx.arc(c, c, r, 0, Math.PI * 2);
        ctx.clip();

        // Ocean: deep blue, lighter where the light falls
        const ocean = ctx.createRadialGradient(lightX, lightY, r * 0.05, c, c, r * 1.05);
        ocean.addColorStop(0, '#3f7fc9');
        ocean.addColorStop(0.45, '#1c4c8f');
        ocean.addColorStop(1, '#0a1f45');
        ctx.fillStyle = ocean;
        ctx.fillRect(c - r, c - r, r * 2, r * 2);

        // Continents: soft pearl white
        ctx.fillStyle = 'rgba(236, 244, 250, 0.94)';
        ctx.beginPath();
        land.forEach(ring => {
            // Skip shapes entirely round the back: pushed onto the edge they'd fill the disc
            let visible = false;
            for (let j = 0; j < ring.length && !visible; j += 3) {
                visible = sinLat0 * ring[j] + cosLat0 * ring[j + 1] * Math.cos(ring[j + 2] - lon0) > 0;
            }
            if (!visible) {
                return;
            }
            let first = true;
            for (let j = 0; j < ring.length; j += 3) {
                const dLon = ring[j + 2] - lon0;
                const cosD = Math.cos(dLon);
                const facing = sinLat0 * ring[j] + cosLat0 * ring[j + 1] * cosD;
                let x = ring[j + 1] * Math.sin(dLon);
                let y = cosLat0 * ring[j] - sinLat0 * ring[j + 1] * cosD;
                if (facing <= 0) {
                    const length = Math.hypot(x, y) || 1;   // round the back: onto the edge
                    x /= length;
                    y /= length;
                }
                if (first) {
                    ctx.moveTo(c + r * x, c - r * y);
                    first = false;
                } else {
                    ctx.lineTo(c + r * x, c - r * y);
                }
            }
            ctx.closePath();
        });
        ctx.fill();

        // Shading: light from the top left, falling off into the night side
        const shade = ctx.createRadialGradient(lightX, lightY, r * 0.1, c, c, r * 1.02);
        shade.addColorStop(0, 'rgba(255, 255, 255, 0.1)');
        shade.addColorStop(0.55, 'rgba(0, 10, 30, 0)');
        shade.addColorStop(1, 'rgba(0, 8, 28, 0.62)');
        ctx.fillStyle = shade;
        ctx.fillRect(c - r, c - r, r * 2, r * 2);

        // Specular highlight
        const shine = ctx.createRadialGradient(lightX, lightY, 0, lightX, lightY, r * 0.55);
        shine.addColorStop(0, 'rgba(255, 255, 255, 0.32)');
        shine.addColorStop(1, 'rgba(255, 255, 255, 0)');
        ctx.fillStyle = shine;
        ctx.fillRect(c - r, c - r, r * 2, r * 2);
        ctx.restore();

        // Rim of light, brightest at the top left
        const rim = ctx.createLinearGradient(c - r, c - r, c + r, c + r);
        rim.addColorStop(0, 'rgba(255, 255, 255, 0.75)');
        rim.addColorStop(0.5, 'rgba(180, 215, 255, 0.18)');
        rim.addColorStop(1, 'rgba(180, 215, 255, 0.4)');
        ctx.strokeStyle = rim;
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.arc(c, c, r - 0.75, 0, Math.PI * 2);
        ctx.stroke();

        // Pins, Apple Maps style; the chosen one is red, pulses, and has a glass label
        let label = null;
        markers.forEach(marker => {
            const lat = marker.lat * rad;
            const dLon = marker.lon * rad - lon0;
            const facing = sinLat0 * Math.sin(lat) + cosLat0 * Math.cos(lat) * Math.cos(dLon);
            if (facing <= 0.05) {
                return;
            }
            const x = c + r * Math.cos(lat) * Math.sin(dLon);
            const y = c - r * (cosLat0 * Math.sin(lat) - sinLat0 * Math.cos(lat) * Math.cos(dLon));
            const chosen = marker.id === selected;
            if (chosen) {
                for (const offset of [0, 0.5]) {
                    const pulse = (now / 1700 + offset) % 1;
                    ctx.strokeStyle = `rgba(255, 69, 58, ${0.8 * (1 - pulse)})`;
                    ctx.lineWidth = 2;
                    ctx.beginPath();
                    ctx.arc(x, y, 8 + pulse * 22, 0, Math.PI * 2);
                    ctx.stroke();
                }
                label = { x, y, text: marker.short };
            }
            ctx.shadowColor = 'rgba(0, 0, 0, 0.45)';
            ctx.shadowBlur = 6;
            ctx.shadowOffsetY = 1.5;
            ctx.fillStyle = '#fff';
            ctx.beginPath();
            ctx.arc(x, y, chosen ? 8.5 : 4.6, 0, Math.PI * 2);
            ctx.fill();
            ctx.shadowColor = 'transparent';
            ctx.fillStyle = chosen ? '#ff453a' : '#ff9f0a';
            ctx.beginPath();
            ctx.arc(x, y, chosen ? 6.2 : 2.8, 0, Math.PI * 2);
            ctx.fill();
        });

        if (label) {
            ctx.font = '600 12px -apple-system, "SF Pro Text", system-ui, sans-serif';
            const width = ctx.measureText(label.text).width + 20;
            const lx = Math.min(size - width - 4, Math.max(4, label.x - width / 2));
            const ly = label.y - 40;
            ctx.shadowColor = 'rgba(0, 0, 0, 0.35)';
            ctx.shadowBlur = 10;
            ctx.fillStyle = 'rgba(28, 30, 40, 0.82)';
            ctx.beginPath();
            ctx.roundRect(lx, ly, width, 24, 12);
            ctx.fill();
            ctx.shadowColor = 'transparent';
            ctx.strokeStyle = 'rgba(255, 255, 255, 0.3)';
            ctx.lineWidth = 1;
            ctx.stroke();
            ctx.fillStyle = '#fff';
            ctx.textAlign = 'center';
            ctx.textBaseline = 'middle';
            ctx.fillText(label.text, lx + width / 2, ly + 12.5);
        }
    }

    function frame(now) {
        const seconds = Math.min(0.05, (now - last) / 1000);
        last = now;
        if (target) {
            // Glide to face the chosen track, the short way round
            const dLon = ((target.lon - view.lon + 540) % 360) - 180;
            const ease = reduceMotion ? 1 : 1 - Math.pow(0.03, seconds);
            view.lon += dLon * ease;
            view.lat += (target.lat - view.lat) * ease;
        } else if (!reduceMotion) {
            view.lon = ((view.lon + 12 * seconds + 540) % 360) - 180;
            view.lat += (18 - view.lat) * (1 - Math.pow(0.2, seconds));
        }
        draw(now);
        requestAnimationFrame(frame);
    }

    resize();
    window.addEventListener('resize', resize);
    requestAnimationFrame(frame);

    return {
        spin() {
            target = null;
            selected = null;
        },
        focus(id) {
            const marker = markers.find(m => m.id === id);
            if (marker) {
                selected = id;
                // face the track, tilted a touch so it sits just below the middle
                target = { lat: Math.max(-60, Math.min(60, marker.lat + 8)), lon: marker.lon };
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
    const globe = createGlobe(document.getElementById('globe'), trackOptions
        .filter(option => option.dataset.lat)
        .map(option => ({ id: option.dataset.track, short: option.dataset.short, lat: Number(option.dataset.lat), lon: Number(option.dataset.lon) })));
    let chosenTrack = localStorage.getItem('track') || 'random';
    function chooseTrack(id) {
        if (!trackOptions.some(option => option.dataset.track === id)) {
            id = 'random';
        }
        chosenTrack = id;
        trackOptions.forEach(option => option.setAttribute('aria-checked', String(option.dataset.track === id)));
        const option = trackOptions.find(o => o.dataset.track === id);
        if (id === 'random') {
            globe.spin();
            document.getElementById('globe-series').textContent = 'World';
            setMarquee(document.getElementById('globe-name'), 'Random track');
            document.getElementById('globe-place').textContent = 'Anywhere in the world';
        } else {
            globe.focus(id);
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
        sceneCard.style.setProperty('--photo-filter',
            `saturate(${(1 - grey * 0.55).toFixed(2)}) brightness(${(0.55 + 0.45 * light).toFixed(2)}) contrast(${(1 + 0.08 * (1 - light)).toFixed(2)})`);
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
            const chip = document.getElementById('clock-phase');
            chip.textContent = phase;
            chip.dataset.phase = phase;
        }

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
        const raceClock = document.getElementById('clock-race');
        if (raceClock.dataset.time !== raceText) {
            raceClock.dataset.time = raceText;
            raceClock.innerHTML = segmentDisplay(raceText);
            raceClock.setAttribute('aria-label', `Race time ${raceText}`);
        }
    }

    // ---- Track map (pit wall) ----
    // Every car sits on the outline by its time gap to the leader: the leader is at the
    // start/finish line and a car one second back is one second's worth of track behind.
    // The view is fitted to each track's own shape, so thin and round tracks both fill it.

    const SVG = 'http://www.w3.org/2000/svg';
    const mapSvg = document.getElementById('track-map');
    const mapOutline = document.getElementById('track-outline');
    const mapPaths = ['track-glow', 'track-outline', 'track-line'].map(id => document.getElementById(id));
    const mapStart = document.getElementById('track-start');
    const mapCars = document.getElementById('track-cars');
    const mapLegend = document.getElementById('map-legend');
    const carDots = new Map();   // car number -> { group, circles, label, x, y }
    let trackLength = 0;
    let startDistance = 0;
    let travel = 1;              // +1: cars run against the path's drawing order, -1: with it
    let unit = 1;                // one screen pixel, in the map's own units
    let viewSize = 400;

    function setUpMap(track) {
        travel = track.direction === 'with' ? -1 : 1;
        mapSvg.dataset.series = track.series;
        mapSvg.dataset.travel = track.direction;
        mapPaths.forEach(path => path.setAttribute('d', track.outline));
        trackLength = mapOutline.getTotalLength();

        // Frame the view tightly around this track's outline
        const box = mapOutline.getBBox();
        const pad = Math.max(box.width, box.height) * 0.07;
        mapSvg.setAttribute('viewBox', `${box.x - pad} ${box.y - pad} ${box.width + 2 * pad} ${box.height + 2 * pad}`);
        viewSize = Math.max(box.width, box.height) + 2 * pad;

        // Find how far along the outline the start/finish line is
        const [sx, sy] = track.start;
        let best = Infinity;
        for (let d = 0; d <= trackLength; d += trackLength / 400) {
            const point = mapOutline.getPointAtLength(d);
            const distance = (point.x - sx) ** 2 + (point.y - sy) ** 2;
            if (distance < best) {
                best = distance;
                startDistance = d;
            }
        }
        sizeMap();
    }

    // Keeps dots, labels and the start line the same size on screen whatever the track's scale
    function sizeMap() {
        if (!trackLength) {
            return;
        }
        const view = mapSvg.viewBox.baseVal;
        const box = mapSvg.getBoundingClientRect();
        if (!box.width || !box.height) {
            return;
        }
        unit = 1 / Math.min(box.width / view.width, box.height / view.height);

        const a = mapOutline.getPointAtLength(startDistance);
        const b = mapOutline.getPointAtLength((startDistance + unit) % trackLength);
        const length = Math.hypot(b.x - a.x, b.y - a.y) || 1;
        const nx = -(b.y - a.y) / length * 9 * unit;
        const ny = (b.x - a.x) / length * 9 * unit;
        mapStart.setAttribute('x1', a.x - nx);
        mapStart.setAttribute('y1', a.y - ny);
        mapStart.setAttribute('x2', a.x + nx);
        mapStart.setAttribute('y2', a.y + ny);

        carDots.forEach(sizeDot);
    }

    function sizeDot(dot) {
        const radius = (dot.player ? 7.5 : 3.5) * unit;
        dot.circles.forEach(circle => circle.setAttribute('r', radius));
        if (dot.label) {
            dot.label.setAttribute('font-size', 9.5 * unit);
        }
    }

    window.addEventListener('resize', () => requestAnimationFrame(sizeMap));

    function carDot(car) {
        if (carDots.has(car.number)) {
            return carDots.get(car.number);
        }
        const group = document.createElementNS(SVG, 'g');
        group.classList.add('map-car');
        const dot = { group, circles: [], label: null, player: isPlayer(car), x: null, y: null };
        if (dot.player) {
            group.classList.add('is-player', `player-${car.ai_or_player}`);
            const pulse = document.createElementNS(SVG, 'circle');
            pulse.classList.add('pulse');
            dot.circles.push(pulse);
            group.appendChild(pulse);
        }
        const circle = document.createElementNS(SVG, 'circle');
        circle.classList.add('body');
        dot.circles.push(circle);
        group.appendChild(circle);
        if (dot.player) {
            dot.label = document.createElementNS(SVG, 'text');
            dot.label.textContent = car.number;
            group.appendChild(dot.label);
        }
        mapCars.appendChild(group);
        carDots.set(car.number, dot);
        sizeDot(dot);
        return dot;
    }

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
        if (!trackLength || data.cars.length === 0) {
            return;
        }
        const lapsRun = data.lap - 1;
        const lapTime = lapsRun > 0 ? data.cars[0].total_race_time / lapsRun : DEFAULT_LAP_TIME;

        // Gap to the leader from total race time, which is right even before the first lap
        const leaderTime = data.cars[0].total_race_time;
        const gapOf = car => car.total_race_time - leaderTime;

        // Cars are in race order, so each one sits at least a little behind the car ahead
        let previous = -Infinity;
        data.cars.forEach((car, index) => {
            const dot = carDot(car);
            dot.group.classList.toggle('is-leader', index === 0);
            const behind = Math.max(gapOf(car) / lapTime, previous + MAP_MIN_SPACING);
            previous = behind;
            const along = startDistance + travel * (behind % 1) * trackLength;
            const point = mapOutline.getPointAtLength(((along % trackLength) + trackLength) % trackLength);

            // Glide to small moves; jump straight across for big ones, like being lapped
            const far = dot.x !== null && Math.hypot(point.x - dot.x, point.y - dot.y) > viewSize * 0.2;
            if (far) {
                dot.group.style.transition = 'none';
            }
            dot.group.style.transform = `translate(${point.x}px, ${point.y}px)`;
            if (far) {
                void dot.group.getBoundingClientRect();
                dot.group.style.transition = '';
            }
            dot.x = point.x;
            dot.y = point.y;
        });

        // Player cars draw on top of the field
        data.cars.filter(isPlayer).forEach(car => mapCars.appendChild(carDots.get(car.number).group));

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
    const logOptions = [...document.querySelectorAll('.mini-option')];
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
