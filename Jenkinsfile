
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
                        docker build \
                          -t "$DOCKERHUB_USER/jenkins-docker-cicd:${BUILD_NUMBER}" .

                        printf '%s' "$DOCKERHUB_TOKEN" | docker login \
                          -u "$DOCKERHUB_USER" --password-stdin

                        docker tag \
                          "$DOCKERHUB_USER/jenkins-docker-cicd:${BUILD_NUMBER}" \
                          "$DOCKERHUB_USER/jenkins-docker-cicd:latest"

                        docker push \
                          "$DOCKERHUB_USER/jenkins-docker-cicd:${BUILD_NUMBER}"

                        docker push \
                          "$DOCKERHUB_USER/jenkins-docker-cicd:latest"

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
                        docker pull \
                          "$DOCKERHUB_USER/jenkins-docker-cicd:${BUILD_NUMBER}"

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

