// Declarative pipeline: starts the apps under test, runs API + UI tests in parallel,
// then a load test with a performance gate. Reports are published either way.

// pytest exit codes: 0 = all passed, 1 = some tests failed, 2+ = the run itself broke.
// Failed tests should mark the build UNSTABLE (yellow) through the junit step. A broken run is an error.
def runPytest(String args) {
    int status = sh(script: "uv run pytest ${args}", returnStatus: true)
    if (status > 1) {
        error("pytest could not run (exit code ${status})")
    }
}

pipeline {
    agent any

    options {
        timestamps()
        timeout(time: 30, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '20'))
        disableConcurrentBuilds()
    }

    parameters {
        choice(name: 'SUITE', choices: ['all', 'smoke'], description: 'smoke = only tests marked @pytest.mark.smoke')
        booleanParam(name: 'RUN_PERF', defaultValue: true, description: 'Run the Locust load tests')
        string(name: 'PERF_USERS', defaultValue: '20', description: 'Concurrent simulated users')
        string(name: 'PERF_DURATION', defaultValue: '30s', description: 'Load test duration, e.g. 30s, 2m')
        string(name: 'P95_MS', defaultValue: '500', description: 'Fail if the 95th percentile response time is above this (ms)')
    }

    environment {
        // One Docker network and Compose project per build, so builds never clash with each other
        // or with the stack you run on your machine.
        QA_NETWORK           = "qa-ci-${env.BUILD_NUMBER}"
        COMPOSE_PROJECT_NAME = "qa-ci-${env.BUILD_NUMBER}"
        COMPOSE_FILES        = '-f docker-compose.yml -f docker-compose.ci.yml'

        // Service names on that network (Jenkins joins it in "Start apps").
        API_URL    = 'http://backend:8000/api'
        BASE_URL   = 'http://frontend'
        PERF_HOST  = 'http://perf-lab:8001'

        // Caches kept in the Jenkins home volume between builds.
        UV_CACHE_DIR             = '/var/jenkins_home/.cache/uv'
        PLAYWRIGHT_BROWSERS_PATH = '/var/jenkins_home/.cache/ms-playwright'
        UV_LINK_MODE             = 'copy'
    }

    stages {
        stage('Setup') {
            steps {
                sh 'bash scripts/setup-apps.sh'
                sh 'uv sync --frozen'
                sh 'uv run playwright install chromium'
                sh 'mkdir -p reports test-results'
            }
        }

        stage('Start apps') {
            steps {
                sh 'docker compose $COMPOSE_FILES up -d --build --wait'
                // This build runs inside the Jenkins container. Joining the build's network lets
                // the tests reach the services by name (http://backend:8000 and so on).
                sh 'docker network connect "$QA_NETWORK" "$(hostname)"'
            }
        }

        stage('Functional tests') {
            parallel {
                stage('API') {
                    steps {
                        script {
                            String marker = params.SUITE == 'smoke' ? '-m smoke' : ''
                            runPytest("tests/api ${marker} -n 4 --api-url \"$API_URL\" " +
                                      "--junitxml=reports/api-junit.xml --html=reports/api.html --self-contained-html")
                        }
                    }
                }
                stage('UI') {
                    steps {
                        script {
                            String marker = params.SUITE == 'smoke' ? '-m smoke' : ''
                            runPytest("tests/ui ${marker} -n 2 --api-url \"$API_URL\" --base-url \"$BASE_URL\" " +
                                      "--tracing retain-on-failure --screenshot only-on-failure --output test-results/ui " +
                                      "--junitxml=reports/ui-junit.xml --html=reports/ui.html --self-contained-html")
                        }
                    }
                }
            }
        }

        stage('Performance') {
            // params are empty on a job's very first build (Jenkins learns them from this file),
            // so treat "not set" as "run" here and give the shell variables defaults below.
            when { expression { params.RUN_PERF != false } }
            steps {
                // Unlike failed tests, a missed threshold fails the build (red): a performance gate.
                sh '''
                    uv run locust -f perf/perflab_locustfile.py --host "$PERF_HOST" \
                        --headless -u "${PERF_USERS:-20}" -r 10 -t "${PERF_DURATION:-30s}" --only-summary \
                        --p95-ms "${P95_MS:-500}" --max-fail-ratio 0.05 \
                        --html reports/perf-perflab.html --csv reports/perf-perflab
                '''
                sh '''
                    uv run locust -f perf/realworld_locustfile.py --host "${API_URL%/api}" \
                        --headless -u "${PERF_USERS:-20}" -r 5 -t "${PERF_DURATION:-30s}" --only-summary \
                        --p95-ms "${P95_MS:-500}" --max-fail-ratio 0.01 \
                        --html reports/perf-realworld.html --csv reports/perf-realworld
                '''
            }
        }
    }

    post {
        always {
            junit testResults: 'reports/*-junit.xml', allowEmptyResults: true
            archiveArtifacts artifacts: 'reports/**, test-results/**', allowEmptyArchive: true
            publishHTML(target: [reportName: 'Test report', reportDir: 'reports',
                                 reportFiles: 'api.html,ui.html', reportTitles: 'API,UI',
                                 keepAll: true, alwaysLinkToLastBuild: true, allowMissing: true])
            publishHTML(target: [reportName: 'Load test report', reportDir: 'reports',
                                 reportFiles: 'perf-perflab.html,perf-realworld.html', reportTitles: 'perf-lab,RealWorld',
                                 keepAll: true, alwaysLinkToLastBuild: true, allowMissing: true])

            // Leave the network first, otherwise Compose can't remove it.
            sh 'docker network disconnect "$QA_NETWORK" "$(hostname)" || true'
            sh 'docker compose $COMPOSE_FILES down -v --remove-orphans || true'
        }
        cleanup {
            cleanWs()
        }
    }
}
