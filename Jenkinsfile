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

        stage('1.1. Auditoria de Dependencias (pip)') {
            steps {
                echo 'Ejecutando auditoria de dependencias Python con pip...'
                sh '''
                    docker run --rm ${APP_NAME}:latest bash -c "
                        pip install -q pip-audit &&
                        pip list &&
                        pip-audit -r /app/requirements.txt
                    "
                '''
            }
        }

        stage('2. Pruebas y Revision SAST') {
            steps {
                echo 'Ejecutando analisis estatico de seguridad con Bandit...'
                sh '''
                    docker run --rm ${APP_NAME}:latest bash -c "
                        pip install -q bandit &&
                        bandit -r /app/app.py /app/init_db.py -f txt
                    "
                '''
            }
        }

        stage('3. Despliegue (Deploy)') {
            steps {
                echo 'Desplegando contenedor en la red DevSecOps...'
                sh 'docker rm -f ${APP_NAME} || true'
                sh 'docker run -d --name ${APP_NAME} --network ${NETWORK_NAME} -p 5000:5000 ${APP_NAME}:latest'
                sh 'sleep 5'
            }
        }

        stage('4. Pruebas Automatizadas DAST (OWASP ZAP)') {
            steps {
                echo 'Ejecutando escaneo dinamico autenticado con OWASP ZAP...'
                sh '''
                    docker run --rm --network ${NETWORK_NAME} \
                        ghcr.io/zaproxy/zaproxy:stable \
                        zap-baseline.py -t http://${APP_NAME}:5000/dashboard -I \
                        -z "-config replacer.full_list(0).description=auth -config replacer.full_list(0).enabled=true -config replacer.full_list(0).matchtype=REQ_HEADER -config replacer.full_list(0).matchstr=Cookie -config replacer.full_list(0).regex=false -config replacer.full_list(0).replacement=user_session=admin" > zap_output.txt || true
                '''
                sh 'cat zap_output.txt'
            }
        }
    }

    post {
        always {
            archiveArtifacts artifacts: 'zap_output.txt', allowEmptyArchive: true
        }
    }
}