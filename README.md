# Jenkins + Docker + GitHub: Complete CI/CD Project

A beginner-friendly project that automates testing, Docker image
creation, publishing to Docker Hub, and deployment of a Python Flask
application.

## 1. Architecture and workflow

``` text
Developer changes code
        |
        v
GitHub repository (main)
        |
        | Jenkins Poll SCM checks for changes
        v
Jenkins Pipeline
  1. Checkout source code
  2. Create Python virtual environment
  3. Install requirements
  4. Run pytest tests
  5. Build Docker image
  6. Push numbered tag and latest tag to Docker Hub
  7. Pull image and replace devops-app container
        |
        v
Flask application: http://localhost:5000
Health endpoint:    http://localhost:5000/health
```

  Tool                 Purpose
  -------------------- -----------------------------------------
  Git/GitHub           Version control and source-code hosting
  Jenkins              CI/CD pipeline automation
  Docker               Package and run the application
  Docker Hub           Store Docker images
  Python/Flask         Application runtime and web framework
  pytest               Automated tests
  WSL/Linux terminal   Local development and commands
  Docker Desktop       Docker engine on Windows

## 2. Repository structure

Repository: `https://github.com/Naveen-Deekshith/jenkins-docker-cicd`

``` text
jenkins-docker-cicd/
├── app.py
├── test_app.py
├── requirements.txt
├── Dockerfile
├── Jenkinsfile
└── .gitignore
```

### app.py

``` python
from flask import Flask

app = Flask(__name__)

@app.route("/")
def home():
    return (
        "<html><head><title>My DevOps Application</title></head><body>"
        "<h1>Welcome to My DevOps Project!</h1>"
        "<h2>Jenkins + Docker + GitHub</h2>"
        "<p>Automated CI/CD deployment is working!</p>"
        "</body></html>"
    )

@app.route("/health")
def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
```

### requirements.txt

``` text
Flask==3.1.1
pytest==8.3.5
```

### test_app.py

``` python
from app import app

def test_home():
    client = app.test_client()
    response = client.get("/")
    assert response.status_code == 200
    assert b"Welcome to My DevOps Project!" in response.data

def test_health():
    client = app.test_client()
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json["status"] == "healthy"
```

### Application Dockerfile

This Dockerfile is in the application repository. It is separate from
the custom Jenkins image Dockerfile.

``` dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
EXPOSE 5000
CMD ["python", "app.py"]
```

### .gitignore

``` gitignore
__pycache__/
.pytest_cache/
.venv/
*.pyc
.env
```

### Jenkinsfile

Create a Jenkins credential with ID `dockerhub-creds`, kind **Username
with password**, containing your Docker Hub username and a Docker Hub
personal access token.

``` groovy
pipeline {
    agent any

    stages {
        stage('Checkout') {
            steps {
                echo 'Getting code from GitHub'
                checkout scm
            }
        }

        stage('Install Dependencies') {
            steps {
                sh '''
                    python3 -m venv .venv
                    . .venv/bin/activate
                    pip install -r requirements.txt
                '''
            }
        }

        stage('Test Application') {
            steps {
                sh '''
                    . .venv/bin/activate
                    pytest -v
                '''
            }
        }

        stage('Build and Push Docker Image') {
            steps {
                withCredentials([
                    usernamePassword(
                        credentialsId: 'dockerhub-creds',
                        usernameVariable: 'DOCKERHUB_USER',
                        passwordVariable: 'DOCKERHUB_TOKEN'
                    )
                ]) {
                    sh '''
                        docker build -t "$DOCKERHUB_USER/jenkins-docker-cicd:${BUILD_NUMBER}" .

                        printf '%s' "$DOCKERHUB_TOKEN" | docker login \
                          -u "$DOCKERHUB_USER" --password-stdin

                        docker tag \
                          "$DOCKERHUB_USER/jenkins-docker-cicd:${BUILD_NUMBER}" \
                          "$DOCKERHUB_USER/jenkins-docker-cicd:latest"

                        docker push "$DOCKERHUB_USER/jenkins-docker-cicd:${BUILD_NUMBER}"
                        docker push "$DOCKERHUB_USER/jenkins-docker-cicd:latest"
                        docker logout
                    '''
                }
            }
        }

        stage('Deploy Application') {
            steps {
                withCredentials([
                    usernamePassword(
                        credentialsId: 'dockerhub-creds',
                        usernameVariable: 'DOCKERHUB_USER',
                        passwordVariable: 'DOCKERHUB_TOKEN'
                    )
                ]) {
                    sh '''
                        docker pull "$DOCKERHUB_USER/jenkins-docker-cicd:${BUILD_NUMBER}"
                        docker rm -f devops-app || true
                        docker run -d \
                          --name devops-app \
                          --restart unless-stopped \
                          -p 5000:5000 \
                          "$DOCKERHUB_USER/jenkins-docker-cicd:${BUILD_NUMBER}"
                    '''
                }
            }
        }
    }

    post {
        success {
            echo 'CI/CD Pipeline completed successfully!'
        }
        failure {
            echo 'CI/CD Pipeline failed. Check Console Output.'
        }
    }
}
```

## 3. Prerequisites

-   Windows with WSL/Linux terminal.
-   Docker Desktop installed and running; WSL integration enabled.
-   Git, Python 3, and Docker CLI available in WSL.
-   GitHub account and repository.
-   Docker Hub account.
-   Jenkins running in Docker at `http://localhost:8090`.

Check tools in WSL:

``` bash
docker --version
docker ps
git --version
python3 --version
```

## 4. Jenkins installation and Docker configuration

The lab Jenkins image is based on Jenkins LTS with Java 21 and includes
Python, pip, venv, Docker CLI, Git, and curl.

Example Jenkins Dockerfile:

``` dockerfile
FROM jenkins/jenkins:lts-jdk21
USER root
RUN apt-get update && \\
    apt-get install -y python3 python3-pip python3-venv docker.io git curl && \\
    rm -rf /var/lib/apt/lists/*
```

Build the image:

``` bash
docker build -t my-jenkins .
```

Run Jenkins:

``` bash
docker run -d --name jenkins \\
  -p 8090:8080 \\
  -p 50000:50000 \\
  -v jenkins_home:/var/jenkins_home \\
  -v /var/run/docker.sock:/var/run/docker.sock \\
  my-jenkins
```

Open `http://localhost:8090`.

Useful checks:

``` bash
docker ps -a
docker logs --tail 80 jenkins
docker exec jenkins java -version
docker exec jenkins docker ps
```

If Jenkins is stopped:

``` bash
docker start jenkins
```

The named `jenkins_home` volume preserves Jenkins settings and jobs when
you recreate the container, provided you reuse the same volume.

**Lab security warning:** Running Jenkins as root and mounting
`/var/run/docker.sock` gives Jenkins powerful control over the Docker
host. Keep this setup local; do not expose it publicly or use it
unchanged in production. Production systems should use isolated,
least-privilege agents, secure credentials, and network controls.

## 5. Create and push the GitHub project

Create a GitHub repository named `jenkins-docker-cicd`. Create the
project files above in `~/jenkins-docker-cicd`.

``` bash
mkdir -p ~/jenkins-docker-cicd
cd ~/jenkins-docker-cicd
git init
git branch -M main
```

After creating the files:

``` bash
git add .
git commit -m "Add Flask app and Jenkins CI/CD pipeline"
git remote add origin https://github.com/Naveen-Deekshith/jenkins-docker-cicd.git
git push -u origin main
```

If the remote repository already contains an initial commit and push is
rejected as non-fast-forward:

``` bash
git pull origin main --allow-unrelated-histories --no-edit
git push -u origin main
```

If `origin` already exists, do not add it again; check with
`git remote -v`. Use secure GitHub authentication and never commit
tokens or passwords.

## 6. Create Docker Hub repository and token

1.  Sign in to Docker Hub.
2.  Create a repository named `jenkins-docker-cicd` (lowercase).
3.  For this learning project, choose Public if you want the image
    publicly pullable.
4.  In account settings, create a personal access token with **Read &
    Write** permissions.
5.  Copy and store the token securely. Do not share it or commit it to
    Git.

Use the access token in Jenkins, not your Docker Hub account password.

## 7. Add Docker Hub credentials to Jenkins

Navigate: **Manage Jenkins → Credentials → System → Global credentials
(unrestricted) → Add Credentials**.

Choose **Username with password** and enter:

  Field         Value
  ------------- ----------------------------------
  Kind          Username with password
  Scope         Global
  Username      Your Docker Hub username
  Password      Docker Hub personal access token
  ID            `dockerhub-creds`
  Description   `Docker Hub Jenkins Credentials`

Click **Create**. The ID must match the Jenkinsfile exactly.

## 8. Create and configure the Jenkins Pipeline job

1.  On Jenkins Dashboard, click **New Item**.
2.  Name it `jenkins-docker-cicd`.
3.  Select **Pipeline**, then click **OK**.
4.  In the Pipeline section, set **Definition** to
    `Pipeline script from SCM`.
5.  Set **SCM** to `Git`.
6.  Repository URL:
    `https://github.com/Naveen-Deekshith/jenkins-docker-cicd.git`
7.  Credentials: **None** if the repository is public; configure Git
    credentials if private.
8.  Branch Specifier: `*/main`
9.  Script Path: `Jenkinsfile`
10. Click **Save**.

### Configure Poll SCM

In **Configure → Build Triggers**:

1.  Tick **Poll SCM**.
2.  Enter:

``` text
H/2 * * * *
```

3.  Click **Save**.

This checks GitHub approximately every two minutes. GitHub cannot
normally send a webhook to Jenkins available only at localhost; polling
is suitable for this local lab.

## 9. Run the first pipeline

1.  Open the `jenkins-docker-cicd` job.
2.  Click **Build Now**.
3.  Under Build History, open the new build number.
4.  Click **Console Output**.
5.  Review the stage logs.

Expected stages: Checkout, Install Dependencies, Test Application, Build
and Push Docker Image, Deploy Application.

Successful output ends with:

``` text
CI/CD Pipeline completed successfully!
Finished: SUCCESS
```

## 10. Verify the deployment

Application page: `http://localhost:5000`

Expected text: - Welcome to My DevOps Project! - Jenkins + Docker +
GitHub - Automated CI/CD deployment is working!

Health endpoint: `http://localhost:5000/health`

Expected JSON:

``` json
{"status": "healthy"}
```

Or test from terminal:

``` bash
curl http://localhost:5000/health
```

Check the container:

``` bash
docker ps
```

Look for `devops-app` and a port mapping similar to
`0.0.0.0:5000->5000/tcp`.

In Docker Hub repository `jenkins-docker-cicd`, each build publishes: -
`<DOCKERHUB_USER>/jenkins-docker-cicd:<BUILD_NUMBER>` -
`<DOCKERHUB_USER>/jenkins-docker-cicd:latest`

## 11. Demonstrate automatic deployment with a code change

``` bash
cd ~/jenkins-docker-cicd
nano app.py
```

Change the heading:

``` html
<h1>Welcome to My DevOps Project!</h1>
```

to:

``` html
<h1>Welcome to My Automated CI/CD Project!</h1>
```

Save nano with `Ctrl+O`, press Enter, then `Ctrl+X`.

Commit and push:

``` bash
git add app.py
git commit -m "Update welcome message"
git push origin main
```

Wait for Poll SCM (approximately two minutes, plus build time), or click
**Build Now** to trigger immediately. Wait for `Finished: SUCCESS`, then
refresh `http://localhost:5000`. The updated heading should appear.

## 12. Troubleshooting

### Jenkins page says connection refused

``` bash
docker ps -a
docker start jenkins
docker logs --tail 80 jenkins
```

Confirm port mapping `8090:8080`, then open `http://localhost:8090`.

### Docker command fails inside Jenkins

``` bash
docker exec jenkins docker ps
```

Confirm Docker Desktop is running and the Jenkins container has the
Docker socket mount.

### Jenkins cannot find `dockerhub-creds`

Confirm the credential ID is exactly `dockerhub-creds` and is available
to the job.

### Docker push is denied

Check the Docker Hub username, repository name, and that the token is
valid with Read & Write permissions.

### Git checkout fails

Check the repository URL, branch, repository visibility, and Git
credentials if private.

### Tests fail

``` bash
cd ~/jenkins-docker-cicd
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -v
deactivate
```

### Port 5000 is already in use

Run `docker ps` and identify what is using port 5000. Stop only the
confirmed conflicting container or process.

### Application does not show the latest version

``` bash
docker ps
docker logs devops-app
```

Check the latest Jenkins build and confirm the deployment stage replaced
the `devops-app` container.

## 13. Operational and security notes

-   Jenkins deploys to the same Docker engine through the mounted Docker
    socket.
-   The deployment removes the old `devops-app` container before
    starting the new one, so a brief interruption is possible.
-   The pipeline publishes a build-number tag and updates `latest`.
-   This is a learning project, not a production-ready service.
-   For production, consider non-root containers, isolated Jenkins
    agents, secure secrets management, image scanning, pinned base-image
    digests, health checks, TLS, access controls, and rollback
    procedures.

## 14. Final checklist

-   [ ] Jenkins opens at `http://localhost:8090`.
-   [ ] Jenkins can run Docker commands.
-   [ ] GitHub contains `app.py`, `test_app.py`, `requirements.txt`,
    `Dockerfile`, `Jenkinsfile`, and `.gitignore`.
-   [ ] Docker Hub repository `jenkins-docker-cicd` exists.
-   [ ] Jenkins credential `dockerhub-creds` exists.
-   [ ] Pipeline job points to GitHub `main` and `Jenkinsfile`.
-   [ ] Poll SCM is configured.
-   [ ] Pipeline ends with `Finished: SUCCESS`.
-   [ ] Docker Hub has numbered and `latest` tags.
-   [ ] `devops-app` container is running.
-   [ ] Application opens at `http://localhost:5000`.
-   [ ] `/health` returns `{"status":"healthy"}`.
-   [ ] A new GitHub commit triggers a build and updates the app.

## Conclusion

GitHub stores the source code, Jenkins checks out and tests it, Docker
packages it, Docker Hub stores the image, and Jenkins deploys the
container. A later code push can trigger the same workflow automatically
through Poll SCM.
