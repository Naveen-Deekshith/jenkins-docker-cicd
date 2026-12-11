
from flask import Flask

app = Flask(__name__)

@app.route("/")
def home():
    return """
    <html>
        <head>
            <title>My DevOps Application</title>
        </head>
        <body>
            <h1>Welcome to My DevOps Project!</h1>
            <h2>Jenkins + Docker + GitHub</h2>
            <p>Automated CI/CD deployment is working!</p>
            <p>This is my second project</p>
        </body>
    </html>
    """

@app.route("/health")
def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)

