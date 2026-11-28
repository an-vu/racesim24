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
 * Creates one row per car in a standings table and returns a function that fills them.
 * Each column is { value: car => text, numeric: bool, low: car => bool }.
 * The position column is added in front automatically.
 */
function createStandings(tbody, columns, rowCount = 16) {
    const rows = Array.from({ length: rowCount }, (_, index) => {
        const tr = document.createElement('tr');
        const cells = [index + 1, ...columns.map(() => '--')].map((text, i) => {
            const td = document.createElement('td');
            td.textContent = text;
            if (i > 0 && columns[i - 1].numeric) {
                td.className = 'num';
            }
            tr.appendChild(td);
            return td;
        });
        tbody.appendChild(tr);
        return { tr, cells };
    });

    return function fill(cars) {
        cars.forEach((car, index) => {
            const row = rows[index];
            if (!row) {
                return;
            }
            row.tr.classList.toggle('player-row', isPlayer(car));
            columns.forEach((column, i) => {
                const cell = row.cells[i + 1];
                cell.textContent = column.value(car);
                cell.classList.toggle('is-low', Boolean(column.low && column.low(car)));
            });
        });
    };
}

// ---------------------------------------------------------------------------
// Setup page (setup.html)
// ---------------------------------------------------------------------------

function initializeSetupPage() {
    const players = [1, 2].map(n => ({
        picture: document.getElementById(`player${n}-picture`),
        name: document.getElementById(`player${n}-name`),
        imageIndex: Math.floor(Math.random() * PROFILE_IMAGES.length)
    }));

    // Clicking a picture cycles through the profile images
    players.forEach(player => {
        player.picture.style.backgroundImage = profileUrl(PROFILE_IMAGES[player.imageIndex]);
        player.picture.addEventListener('click', () => {
            player.imageIndex = (player.imageIndex + 1) % PROFILE_IMAGES.length;
            player.picture.style.backgroundImage = profileUrl(PROFILE_IMAGES[player.imageIndex]);
        });
        player.name.addEventListener('input', () => player.name.classList.remove('invalid'));
        player.name.addEventListener('keydown', event => {
            if (event.key === 'Enter') {
                startRace();
            }
        });
    });

    // Track picker: one choice at a time, remembered for next time
    const trackOptions = [...document.querySelectorAll('.track-option')];
    let chosenTrack = localStorage.getItem('track') || 'random';
    function chooseTrack(id) {
        if (!trackOptions.some(option => option.dataset.track === id)) {
            id = 'random';
        }
        chosenTrack = id;
        trackOptions.forEach(option => option.setAttribute('aria-checked', String(option.dataset.track === id)));
    }
    trackOptions.forEach(option => option.addEventListener('click', () => chooseTrack(option.dataset.track)));
    chooseTrack(chosenTrack);

    async function startRace() {
        const missing = players.filter(player => !player.name.value.trim());
        if (missing.length) {
            missing.forEach(player => {
                player.name.classList.remove('invalid');
                void player.name.offsetWidth;  // restart the shake animation
                player.name.classList.add('invalid');
            });
            missing[0].name.focus();
            return;
        }

        players.forEach((player, i) => {
            localStorage.setItem(`player${i + 1}Picture`, PROFILE_IMAGES[player.imageIndex]);
        });
        localStorage.setItem('track', chosenTrack);

        try {
            const data = await postJSON('/initialize_race', {
                player1_name: players[0].name.value.trim(),
                player2_name: players[1].name.value.trim(),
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
        { value: car => car.number },
        { value: car => car.name },
        { value: car => car.to_leader.toFixed(2), numeric: true },
        { value: car => car.total_race_time.toFixed(1), numeric: true },
        { value: car => `${car.tire_life.toFixed(0)}%`, numeric: true, low: car => car.tire_life <= LOW_TIRE },
        { value: car => `${car.fuel_level.toFixed(0)}%`, numeric: true, low: car => car.fuel_level <= LOW_FUEL }
    ]);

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
        fillStandings(data.cars);
        renderPlayerCards(data.cars);
        renderFeed(data.events || []);
        if (data.track) {
            renderTrack(data.track);
            renderMap(data);
        }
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
        document.getElementById('track-name').textContent = track.name;
        document.getElementById('track-location').textContent = track.location;
        document.getElementById('weather-temp').textContent = `${weather.temperature}°`;
        document.getElementById('weather-icon').innerHTML = `<svg viewBox="0 0 24 24">${look.icon}</svg>`;
        document.getElementById('weather-condition').textContent = `${weather.condition} · Track ${weather.surface.toLowerCase()}`;
        document.getElementById('weather-range').textContent = `H:${weather.high}° L:${weather.low}°`;

        setUpMap(track);
    }

    // ---- Track map ----
    // Every car sits on the outline by its time gap to the leader: the leader is at the
    // start/finish line and a car one second back is one second's worth of track behind.

    const mapOutline = document.getElementById('track-outline');
    const mapLine = document.getElementById('track-line');
    const mapStart = document.getElementById('track-start');
    const mapCars = document.getElementById('track-cars');
    const mapLegend = document.getElementById('map-legend');
    const carDots = new Map();   // car number -> { group, x, y }
    let trackLength = 0;
    let startDistance = 0;

    function setUpMap(track) {
        mapOutline.setAttribute('d', track.outline);
        mapLine.setAttribute('d', track.outline);
        trackLength = mapOutline.getTotalLength();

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

        // A short line across the track at the start/finish
        const a = mapOutline.getPointAtLength(startDistance);
        const b = mapOutline.getPointAtLength((startDistance + 1) % trackLength);
        const length = Math.hypot(b.x - a.x, b.y - a.y) || 1;
        const nx = -(b.y - a.y) / length * 9;
        const ny = (b.x - a.x) / length * 9;
        mapStart.setAttribute('x1', a.x - nx);
        mapStart.setAttribute('y1', a.y - ny);
        mapStart.setAttribute('x2', a.x + nx);
        mapStart.setAttribute('y2', a.y + ny);
    }

    function carDot(car) {
        if (carDots.has(car.number)) {
            return carDots.get(car.number);
        }
        const group = document.createElementNS('http://www.w3.org/2000/svg', 'g');
        group.classList.add('map-car');
        const circle = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
        circle.setAttribute('r', isPlayer(car) ? 7 : 3.5);
        group.appendChild(circle);
        if (isPlayer(car)) {
            group.classList.add('is-player', `player-${car.ai_or_player}`);
            const label = document.createElementNS('http://www.w3.org/2000/svg', 'text');
            label.textContent = car.number;
            group.appendChild(label);
        }
        mapCars.appendChild(group);
        const dot = { group, x: null, y: null };
        carDots.set(car.number, dot);
        return dot;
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
        data.cars.forEach(car => {
            const dot = carDot(car);
            const behind = Math.max(gapOf(car) / lapTime, previous + MAP_MIN_SPACING);
            previous = behind;
            const point = mapOutline.getPointAtLength((startDistance + (behind % 1) * trackLength) % trackLength);

            // Glide to small moves; jump straight across for big ones, like being lapped
            const far = dot.x !== null && Math.hypot(point.x - dot.x, point.y - dot.y) > 60;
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

        // Left of the map: who leads and how many laps are left
        document.getElementById('map-leader').textContent = data.cars[0].name;
        document.getElementById('map-laps-left').textContent = Math.max(0, data.lap_count - data.lap + 1);

        // Right of the map: each player's color, name, place, and gap to the leader
        mapLegend.replaceChildren(...data.cars
            .map((car, index) => ({ car, place: index + 1 }))
            .filter(({ car }) => isPlayer(car))
            .sort((a, b) => a.car.ai_or_player - b.car.ai_or_player)
            .map(({ car, place }) => {
                const item = document.createElement('li');
                item.className = `player-${car.ai_or_player}`;
                const dot = document.createElement('span');
                dot.className = 'dot';
                const name = document.createElement('span');
                name.className = 'name';
                name.textContent = car.name;
                const position = document.createElement('span');
                position.className = 'place';
                position.textContent = `P${place}`;
                const gap = document.createElement('span');
                gap.className = 'gap';
                gap.textContent = place === 1 ? 'Leading' : `+${gapOf(car).toFixed(2)}s`;
                item.append(dot, name, position, gap);
                return item;
            }));
    }

    function renderPlayerCards(cars) {
        playerCards.forEach(card => {
            const car = cars.find(c => c.number === card.number);
            if (!car) {
                return;
            }
            card.car = car;
            card.title.textContent = `#${car.number} ${car.name}`;
            setMeter(card.tireBar, card.tireText, car.tire_life, LOW_TIRE);
            setMeter(card.fuelBar, card.fuelText, car.fuel_level, LOW_FUEL);
            card.radios.forEach(radio => {
                radio.checked = Number(radio.value) === car.push_tire;
            });
        });
    }

    function setMeter(bar, text, value, low) {
        const percent = Math.max(0, Math.min(100, value));
        bar.style.width = `${percent}%`;
        bar.classList.toggle('is-low', value <= low);
        text.textContent = `${value.toFixed(0)}%`;
    }

    // Shows everything that happened on the most recent lap with news, e.g. "Lap 84: CHA crashed · An pitted"
    function renderFeed(events) {
        feed.replaceChildren();
        feed.classList.toggle('is-alert', Boolean(feedAlert));

        if (feedAlert) {
            feed.textContent = feedAlert;
        } else if (events.length) {
            const lap = events[events.length - 1].lap;
            feed.append(`Lap ${lap}: `);
            events.filter(event => event.lap === lap).forEach((event, i) => {
                if (i > 0) {
                    feed.append(' · ');
                }
                const span = document.createElement('span');
                span.textContent = event.text;
                if (event.player) {
                    span.className = 'is-player';
                }
                feed.append(span);
            });
        }

        // Hovering the feed shows the recent history
        feed.title = events.slice(-10).reverse().map(event => `Lap ${event.lap}: ${event.text}`).join('\n');

        if (feed.textContent !== lastFeedText) {
            lastFeedText = feed.textContent;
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
    // Runs laps on a timer and pauses when a player car runs low on tires or fuel.

    let autoPlaying = false;
    let autoPlayTimer = null;

    function startAutoPlay() {
        autoPlaying = true;
        autoPlayButton.setAttribute('aria-pressed', 'true');
        autoPlayButton.textContent = '❚❚ Pause';
        document.body.classList.add('racing');
        autoPlayStep();
    }

    function stopAutoPlay() {
        autoPlaying = false;
        clearTimeout(autoPlayTimer);
        autoPlayButton.setAttribute('aria-pressed', 'false');
        autoPlayButton.textContent = '▶ Auto Play';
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
        const warning = lowLevelWarning();
        if (warning) {
            stopAutoPlay();
            showFeedAlert(`Paused: ${warning}`);
            return;
        }
        autoPlayTimer = setTimeout(autoPlayStep, AUTO_PLAY_DELAY_MS);
    }

    // Warns once per stint when a player car's tires or fuel run low
    function lowLevelWarning() {
        const warnings = [];
        playerCards.forEach(({ car }) => {
            if (!car) {
                return;
            }
            [['tire', car.tire_life, LOW_TIRE, 'tires'], ['fuel', car.fuel_level, LOW_FUEL, 'fuel']]
                .forEach(([kind, value, low, label]) => {
                    const key = `${car.number}-${kind}`;
                    if (value > low) {
                        warned.delete(key);
                    } else if (!warned.has(key)) {
                        warned.add(key);
                        warnings.push(`${car.name}'s ${label} at ${value.toFixed(0)}%`);
                    }
                });
        });
        return warnings.join(', ');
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

    function startClock() {
        const clock = document.getElementById('clock-button');
        let showDate = false;
        const tick = () => {
            const now = new Date();
            clock.textContent = showDate
                ? now.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' })
                : now.toLocaleTimeString();
        };
        clock.addEventListener('click', () => {
            showDate = !showDate;
            tick();
        });
        tick();
        setInterval(tick, 1000);
    }

    // ---- Wire up ----

    autoPlayButton.addEventListener('click', () => (autoPlaying ? stopAutoPlay() : startAutoPlay()));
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

    startClock();
    refresh();
}

// ---------------------------------------------------------------------------
// Results page (end.html)
// ---------------------------------------------------------------------------

function initializeEndPage() {
    const fillStandings = createStandings(document.getElementById('end-standings-table-body'), [
        { value: car => car.number },
        { value: car => car.name },
        { value: car => car.to_leader.toFixed(2), numeric: true },
        { value: car => car.total_race_time.toFixed(1), numeric: true }
    ]);

    document.getElementById('reset-button-2').addEventListener('click', resetAndGoToSetup);

    getJSON('/api/race')
        .then(data => {
            fillStandings(data.cars);

            const winner = data.cars[0];
            if (winner) {
                document.getElementById('winner').textContent = isPlayer(winner)
                    ? `Winner: ${winner.name}, good job!`
                    : `Winner: ${winner.name}, better luck next time!`;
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
