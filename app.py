from flask import Flask,render_template

app = Flask(__name__)

@app.route("/")
@app.route("/home")
def home():
    return render_template("home.html")



@app.route("/about")
def about():
    return render_template ("about.html")
@app.route("/contact")
def contact():
    return render_template ("contact.html")
@app.route("/profile")
def profile():
    return render_template ("profile.html")
@app.route("/notices")
def notices():
    return render_template ("notices.html")
@app.route("/events")
def events():
    return render_template ("events.html")

if __name__ == "__main__":
    app.run(debug=True)

