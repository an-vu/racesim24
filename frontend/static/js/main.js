// RaceSim 24: one script for every page. The body id picks which page to set up.

const PLAYER_NUMBERS = [2, 3];      // the two player cars, in player order
const LOW_TIRE = 15;                // percent: warn and pause auto-play at or below this
const LOW_FUEL = 10;                // percent
const AUTO_PLAY_DELAY_MS = 350;     // pause between laps while auto-play runs
const PROFILE_IMAGES = Array.from({ length: 12 }, (_, i) => `profile${i + 1}.png`);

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

        try {
            const data = await postJSON('/initialize_race', {
                player1_name: players[0].name.value.trim(),
                player2_name: players[1].name.value.trim()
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

    const aboutButton = document.getElementById('about-button');
    const aboutPanel = document.getElementById('about-panel');
    aboutButton.addEventListener('click', () => {
        aboutPanel.hidden = !aboutPanel.hidden;
        aboutButton.setAttribute('aria-expanded', String(!aboutPanel.hidden));
    });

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
