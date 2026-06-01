// Theme Toggle Logic
const toggleSwitch = document.getElementById('checkbox');
const currentTheme = localStorage.getItem('theme');

if (currentTheme) {
    document.documentElement.setAttribute('data-theme', currentTheme);
    if (currentTheme === 'light') {
        toggleSwitch.checked = true;
    }
}

toggleSwitch.addEventListener('change', function(e) {
    if (e.target.checked) {
        document.documentElement.setAttribute('data-theme', 'light');
        localStorage.setItem('theme', 'light');
    } else {
        document.documentElement.setAttribute('data-theme', 'dark');
        localStorage.setItem('theme', 'dark');
    }
});

// Tab Switching Logic
function switchTab(tab) {
    document.getElementById('tab-live').classList.remove('active');
    document.getElementById('tab-pre').classList.remove('active');
    document.getElementById('live-form').style.display = 'none';
    document.getElementById('pre-form').style.display = 'none';

    if (tab === 'live') {
        document.getElementById('tab-live').classList.add('active');
        document.getElementById('live-form').style.display = 'block';
        document.getElementById('prediction-title').innerText = "Live Prediction";
        document.getElementById('live-stats-ribbon').style.display = "flex";
    } else {
        document.getElementById('tab-pre').classList.add('active');
        document.getElementById('pre-form').style.display = 'block';
        document.getElementById('prediction-title').innerText = "Pre-Match Prediction";
        document.getElementById('live-stats-ribbon').style.display = "none";
    }
}

// Live Match Submit
document.getElementById('live-form').addEventListener('submit', async function(e) {
    e.preventDefault();
    const btn = document.getElementById('live-btn');
    const originalText = btn.innerText;
    btn.innerText = "Analyzing...";

    const payload = {
        batting_team: document.getElementById('batting_team').value,
        bowling_team: document.getElementById('bowling_team').value,
        city: document.getElementById('city').value,
        target_runs: parseInt(document.getElementById('target_runs').value),
        current_score: parseInt(document.getElementById('current_score').value),
        overs_completed: parseFloat(document.getElementById('overs_completed').value),
        wickets_out: parseInt(document.getElementById('wickets_out').value)
    };

    try {
        const response = await fetch('http://localhost:8000/predict', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await response.json();
        if(data.error) {
            alert(data.error);
            return;
        }
        updateDashboardLive(data);
    } catch (error) {
        console.error(error);
        alert("Failed to connect to the AI Engine.");
    } finally {
        btn.innerText = originalText;
    }
});

// Pre-Match Submit
document.getElementById('pre-form').addEventListener('submit', async function(e) {
    e.preventDefault();
    const btn = document.getElementById('pre-btn');
    const originalText = btn.innerText;
    btn.innerText = "Simulating Match...";

    const payload = {
        team1: document.getElementById('pre_team1').value,
        team2: document.getElementById('pre_team2').value,
        city: document.getElementById('pre_city').value,
        toss_winner: document.getElementById('pre_toss_winner').value,
        toss_decision: document.getElementById('pre_toss_decision').value
    };

    try {
        const response = await fetch('http://localhost:8000/predict_pre_match', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await response.json();
        if(data.error) {
            alert(data.error);
            return;
        }
        updateDashboardPre(data);
    } catch (error) {
        console.error(error);
        alert("Failed to connect to the AI Engine.");
    } finally {
        btn.innerText = originalText;
    }
});

function animateProgress(winProb, circularProgress, progressValue) {
    let progressStartValue = 0;
    let progressEndValue = Math.round(winProb);
    let speed = 15; 

    if(progressEndValue === 0) {
        progressValue.textContent = `0%`;
        circularProgress.style.background = `conic-gradient(var(--primary) 0deg, var(--progress-bg) 0deg)`;
        return;
    }

    let progress = setInterval(() => {
        if(progressStartValue >= progressEndValue) {
            clearInterval(progress);
        } else {
            progressStartValue++;
            progressValue.textContent = `${progressStartValue}%`;
            circularProgress.style.background = `conic-gradient(var(--primary) ${progressStartValue * 3.6}deg, var(--progress-bg) 0deg)`;
        }
    }, speed);
}

function updateDashboardLive(data) {
    document.getElementById('display-team1').innerText = data.batting_team;
    document.getElementById('display-team2').innerText = data.bowling_team;
    document.getElementById('win-label-text').innerText = `Chances of Winning (${data.batting_team})`;

    animateProgress(data.win_probability, document.getElementById('circular-progress'), document.getElementById('progress-value'));

    document.getElementById('disp-rrr').innerText = data.stats.rrr;
    document.getElementById('disp-crr').innerText = data.stats.crr;

    updateInsights(data.explanations);
}

function updateDashboardPre(data) {
    document.getElementById('display-team1').innerText = data.team1;
    document.getElementById('display-team2').innerText = data.team2;
    document.getElementById('win-label-text').innerText = `Chances of Winning (${data.team1})`;

    animateProgress(data.team1_probability, document.getElementById('circular-progress'), document.getElementById('progress-value'));

    updateInsights(data.explanations);
}

function updateInsights(explanations) {
    const insightsList = document.getElementById('insights-list');
    insightsList.innerHTML = ""; 
    
    if (explanations && explanations.length > 0) {
        explanations.forEach(text => {
            const li = document.createElement('li');
            li.innerText = text;
            insightsList.appendChild(li);
        });
    } else {
        const li = document.createElement('li');
        li.innerText = "Match is evenly poised based on historical data.";
        insightsList.appendChild(li);
    }
}

// Dynamic Dropdown Logic
function setupDynamicDropdowns(team1Id, team2Id, isPreMatch = false) {
    const t1Select = document.getElementById(team1Id);
    const t2Select = document.getElementById(team2Id);
    
    function updateOptions() {
        const t1Val = t1Select.value;
        const t2Val = t2Select.value;
        
        // Prevent same team selection by disabling options
        Array.from(t1Select.options).forEach(opt => {
            opt.disabled = (opt.value === t2Val);
        });
        Array.from(t2Select.options).forEach(opt => {
            opt.disabled = (opt.value === t1Val);
        });

        // Automatically update the toss winner options based on selected teams
        if (isPreMatch) {
            const tossSelect = document.getElementById('pre_toss_winner');
            const currentToss = tossSelect.value;
            tossSelect.innerHTML = ''; // Clear old options
            
            if (t1Val) {
                const opt1 = document.createElement('option');
                opt1.value = t1Val;
                opt1.innerText = t1Val;
                tossSelect.appendChild(opt1);
            }
            if (t2Val) {
                const opt2 = document.createElement('option');
                opt2.value = t2Val;
                opt2.innerText = t2Val;
                tossSelect.appendChild(opt2);
            }
            
            // Keep previous choice if it's still valid
            if(currentToss === t1Val || currentToss === t2Val) {
                tossSelect.value = currentToss;
            }
        }
    }
    
    t1Select.addEventListener('change', updateOptions);
    t2Select.addEventListener('change', updateOptions);
    
    // Initial call to set correct states on page load
    updateOptions();
}

document.addEventListener('DOMContentLoaded', () => {
    setupDynamicDropdowns('batting_team', 'bowling_team', false);
    setupDynamicDropdowns('pre_team1', 'pre_team2', true);
});
