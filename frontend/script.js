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

document.getElementById('prediction-form').addEventListener('submit', async function(e) {
    e.preventDefault();

    // Change button text while loading
    const btn = document.querySelector('.glow-button');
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
        // We assume the FastAPI backend runs on localhost:8000
        const response = await fetch('http://localhost:8000/predict', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });

        const data = await response.json();
        
        if(data.error) {
            alert(data.error);
            btn.innerText = originalText;
            return;
        }

        updateDashboard(data);
    } catch (error) {
        console.error("Error calling backend:", error);
        alert("Failed to connect to the AI Engine. Make sure your FastAPI backend is running on port 8000!");
    } finally {
        btn.innerText = originalText;
    }
});

function updateDashboard(data) {
    // Update Teams
    document.getElementById('display-batting').innerText = data.batting_team;
    document.getElementById('display-bowling').innerText = data.bowling_team;

    // Animate Circular Progress Bar
    const winProb = data.win_probability;
    const circularProgress = document.getElementById('circular-progress');
    const progressValue = document.getElementById('progress-value');
    
    let progressStartValue = 0;
    let progressEndValue = Math.round(winProb);
    let speed = 20; // ms

    if(progressEndValue === 0) progressValue.textContent = `0%`;

    let progress = setInterval(() => {
        if(progressStartValue >= progressEndValue) {
            clearInterval(progress);
        } else {
            progressStartValue++;
            progressValue.textContent = `${progressStartValue}%`;
            // 3.6 degrees = 1%
            circularProgress.style.background = `conic-gradient(var(--primary) ${progressStartValue * 3.6}deg, var(--progress-bg) 0deg)`;
        }
    }, speed);

    // Update Explainability Stats
    document.getElementById('disp-rrr').innerText = data.stats.rrr;
    document.getElementById('disp-crr').innerText = data.stats.crr;

    // Update AI Insights List
    const insightsList = document.getElementById('insights-list');
    insightsList.innerHTML = ""; // clear old
    
    if (data.explanations && data.explanations.length > 0) {
        data.explanations.forEach(text => {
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
