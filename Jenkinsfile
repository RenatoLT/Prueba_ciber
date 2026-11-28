pipeline {
    agent any

    environment {
        APP_NAME = "securedev-app"
        NETWORK_NAME = "devsecops-net"
    }

    stages {
        stage('1. Construccion (Build)') {
            steps {
                echo 'Construyendo imagen Docker de la aplicacion...'
                sh 'docker build -t ${APP_NAME}:latest .'
            }
        }

        stage('2. Pruebas y Revision SAST') {
            steps {
                echo 'Ejecutando analisis estatico de seguridad con Bandit...'
                sh '''
                    docker run --rm -v $(pwd):/src python:3.11-slim bash -c "
                        pip install -q bandit &&
                        bandit -r /src/app.py /src/init_db.py -f txt || true
                    "
                '''
            }
        }

        stage('3. Despliegue (Deploy)') {
            steps {
                echo 'Desplegando contenedor en la red DevSecOps...'
                sh 'docker rm -f ${APP_NAME} || true'
                sh 'docker run -d --name ${APP_NAME} --network ${NETWORK_NAME} -p 5000:5000 ${APP_NAME}:latest'
            }
        }
    }
}