from flask import Flask, request, render_template_string, redirect
from transformers import pipeline
import sqlite3
app = Flask(__name__)

# Create database
conn = sqlite3.connect("history.db", check_same_thread=False)

cursor = conn.cursor()

cursor.execute("""

CREATE TABLE IF NOT EXISTS history (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    text TEXT,

    sentiment TEXT,

    confidence REAL

)

""")

conn.commit()

# Load AI sentiment model
classifier = pipeline("sentiment-analysis")

html = """
<!DOCTYPE html>
<html>

<head>

<title>AI Sentiment Analyzer</title>

<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>

<style>

body{
    margin:0;
    padding:0;
    font-family: Arial, sans-serif;
    color:white;
    overflow-x:hidden;

    background: linear-gradient(
        -45deg,
        #000428,
        #004e92,
        #000000,
        #0f2027
    );

    background-size:400% 400%;

    animation: bgAnimation 15s ease infinite;
}

@keyframes bgAnimation{

    0%{
        background-position:0% 50%;
    }

    50%{
        background-position:100% 50%;
    }

    100%{
        background-position:0% 50%;
    }
}

.container{

    width:80%;
    max-width:700px;

    margin:40px auto;

    background:rgba(255,255,255,0.08);

    backdrop-filter: blur(12px);

    border:1px solid rgba(255,255,255,0.2);

    border-radius:25px;

    padding:30px;

    text-align:center;

    box-shadow:0px 0px 30px rgba(0,255,255,0.4);
}

.robot{

    font-size:90px;

    animation: robotFloat 2s infinite ease-in-out;

    filter: drop-shadow(0px 0px 20px cyan);
}

@keyframes robotFloat{

    0%{
        transform:translateY(0px);
    }

    50%{
        transform:translateY(-15px);
    }

    100%{
        transform:translateY(0px);
    }
}

h1{

    color:#00ffff;

    text-shadow:0px 0px 15px cyan;

    margin-bottom:20px;
}

textarea{

    width:90%;

    height:130px;

    border:none;

    border-radius:15px;

    padding:15px;

    font-size:16px;

    resize:none;

    outline:none;

    background:rgba(255,255,255,0.15);

    color:white;
}

textarea::placeholder{
    color:#ddd;
}

button{

    margin-top:15px;

    padding:12px 22px;

    border:none;

    border-radius:12px;

    cursor:pointer;

    font-size:16px;

    font-weight:bold;

    transition:0.3s;

    background:#00ffff;

    color:black;
}

button:hover{

    transform:scale(1.05);

    background:#ff00ff;

    color:white;

    box-shadow:0px 0px 20px #ff00ff;
}

.result{

    margin-top:25px;

    padding:20px;

    border-radius:20px;

    background:rgba(255,255,255,0.1);

    box-shadow:0px 0px 15px rgba(255,255,255,0.2);
}

.positive{
    color:#00ff99;
}

.negative{
    color:#ff4d4d;
}

.neutral{
    color:#ffd700;
}

.mode-btn{

    float:right;

    margin-bottom:10px;
}

.light-mode{

    background:#f4f4f4;

    color:black;
}

.light-mode .container{

    background:white;

    color:black;
}

.light-mode textarea{

    background:#eee;

    color:black;
}

.light-mode textarea::placeholder{

    color:#666;
}

</style>

</head>

<body id="body">

<div class="container">

<button class="mode-btn" onclick="toggleMode()">
🌙 Mode
</button>

<div class="robot">
🤖
</div>

<h1>
AI Sentiment Analyzer
</h1>

<form method="POST">

<textarea 
name="text"
id="text"
placeholder="Enter your text here..."></textarea>

<br>

<button type="button" onclick="startVoice()">
🎤 Voice Input
</button>

<button type="submit">
Analyze Sentiment
</button>

</form>

{% if result %}

<div class="result">

{% if result['label'] == 'POSITIVE' %}

<h2 class="positive">
😊 POSITIVE
</h2>

{% elif result['label'] == 'NEGATIVE' %}

<h2 class="negative">
😡 NEGATIVE
</h2>

{% else %}

<h2 class="neutral">
😐 NEUTRAL
</h2>

{% endif %}

<h3>
Confidence Score: {{ result['score'] }}
<canvas id="sentimentChart"></canvas>
</h3>
</div>

<h2>📜 History</h2>
<form method="POST">

<button 
type="submit" 
name="clear"
value="1">

🗑️ Clear History

</button>

</form>



{% for item in history %}

<div class="result">

<p><b>Text:</b> {{ item[1] }}</p>

<p><b>Sentiment:</b> {{ item[2] }}</p>

<p><b>Confidence:</b> {{ item[3] }}</p>

</div>

{% endfor %}

{% endif %}
</div>

<script>

function toggleMode(){

    document.body.classList.toggle("light-mode");
}

function startVoice(){

    if ('webkitSpeechRecognition' in window){

        const recognition = new webkitSpeechRecognition();

        recognition.lang = "en-US";

        recognition.start();

        recognition.onresult = function(event){

            document.getElementById("text").value =
            event.results[0][0].transcript;
        };
    }

    else{

        alert("Voice Recognition not supported in this browser");
    }
}

{% if result %}

const ctx = document.getElementById('sentimentChart');

let positive = 0;
let negative = 0;
let neutral = 0;

if ("{{ result['label'] }}" == "POSITIVE"){
    positive = {{ result['score'] }};
}

else if ("{{ result['label'] }}" == "NEGATIVE"){
    negative = {{ result['score'] }};
}

else{
    neutral = {{ result['score'] }};
}

new Chart(ctx, {

    type: 'pie',

    data: {

        labels: [
            'Positive',
            'Negative',
            'Neutral'
        ],

        datasets: [{

            data: [
                positive,
                negative,
                neutral
            ],

            backgroundColor: [
                '#00ff99',
                '#ff4d4d',
                '#ffd700'
            ]
        }]
    }
});

{% endif %}
</script>

</body>
</html>
"""
@app.route("/", methods=["GET", "POST"])
def home():

    result = None

    if request.method == "POST":

        # Clear History
        if "clear" in request.form:

            cursor.execute("DELETE FROM history")

            conn.commit()

            return redirect("/")

        text = request.form["text"]

        prediction = classifier(text)[0]

        label = prediction['label']

        score = prediction['score']

        # Neutral Logic
        if score < 0.75:
            label = "NEUTRAL"

        result = {
            "label": label,
            "score": round(score,4)
        }

        # Save history
        cursor.execute(

            "INSERT INTO history (text, sentiment, confidence) VALUES (?, ?, ?)",

            (text, label, score)

        )

        conn.commit()

    cursor.execute("SELECT * FROM history ORDER BY id DESC")

    history = cursor.fetchall()

    return render_template_string(
        html,
        result=result,
        history=history
    )

if __name__ == "__main__":
    app.run(debug=True)