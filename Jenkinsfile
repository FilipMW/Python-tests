// Declarative pipeline: starts the apps under test, runs one stage per test folder, then load
// tests with a performance gate. Reports are published either way.
//
// Test stages follow the folders in tests/: each runs as its own pytest process with its own
// number of workers, so one stage's workers never pick up another stage's tests.

// pytest exit codes: 0 = all passed, 1 = some tests failed, 5 = no tests selected (e.g. smoke run
// on a stage without smoke tests), anything else = the run itself broke.
// Failed tests mark the build UNSTABLE (yellow) through the junit step. A broken run is an error.
def runPytest(String args) {
    int status = sh(script: "uv run pytest ${args}", returnStatus: true)
    if (status == 5) {
        echo 'No tests selected in this stage'
    } else if (status > 1) {
        error("pytest could not run (exit code ${status})")
    }
}

// The options every stage shares: marker filter, JUnit + HTML + Jira reports named after the stage.
String stageArgs(String name) {
    String marker = params.SUITE == 'smoke' ? '-m smoke' : ''
    return "${marker} --junitxml=reports/${name}-junit.xml --html=reports/${name}.html --self-contained-html " +
           "--jira-results=reports/${name}-jira.json"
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
        // STORE_URL / ADMIN_URL are read by the qa library's settings (src/qa/utils/config.py).
        STORE_URL  = 'http://perf-lab:8001/store'
        ADMIN_URL  = 'http://perf-lab:8001/admin'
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
                // Models are generated from the committed schemas, not committed themselves.
                sh 'uv run python scripts/codegen.py'
                sh 'uv run playwright install chromium'
                sh 'mkdir -p reports test-results'
            }
        }

        stage('Start apps') {
            steps {
                sh 'docker compose $COMPOSE_FILES up -d --build --wait'
                // This build runs inside the Jenkins container. Joining the build's network lets
                // the tests reach the services by name (http://perf-lab:8001 and so on).
                sh 'docker network connect "$QA_NETWORK" "$(hostname)"'
            }
        }

        stage('Component') {
            steps {
                script { runPytest("tests/component -n auto ${stageArgs('component')}") }
            }
        }

        stage('E2E') {
            steps {
                script { runPytest("tests/e2e -n 2 ${stageArgs('e2e')}") }
            }
        }

        stage('RealWorld examples') {
            parallel {
                stage('API') {
                    steps {
                        script { runPytest("tests/realworld/api -n 4 --api-url \"$API_URL\" ${stageArgs('realworld-api')}") }
                    }
                }
                stage('UI') {
                    steps {
                        script {
                            runPytest("tests/realworld/ui -n 2 --api-url \"$API_URL\" --base-url \"$BASE_URL\" " +
                                      "--tracing retain-on-failure --screenshot only-on-failure --output test-results/ui " +
                                      stageArgs('realworld-ui'))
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
                    uv run locust -f perf/journeys/shop_purchase.py --host "$PERF_HOST" \
                        --headless -u "${PERF_USERS:-20}" -r 10 -t "${PERF_DURATION:-30s}" --only-summary \
                        --p95-ms "${P95_MS:-500}" --max-fail-ratio 0.01 \
                        --html reports/perf-shop.html --csv reports/perf-shop
                '''
                sh '''
                    uv run locust -f perf/journeys/perflab.py --host "$PERF_HOST" \
                        --headless -u "${PERF_USERS:-20}" -r 10 -t "${PERF_DURATION:-30s}" --only-summary \
                        --p95-ms "${P95_MS:-500}" --max-fail-ratio 0.05 \
                        --html reports/perf-perflab.html --csv reports/perf-perflab
                '''
                sh '''
                    uv run locust -f perf/journeys/realworld.py --host "${API_URL%/api}" \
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
                                 reportFiles: 'component.html,e2e.html,realworld-api.html,realworld-ui.html',
                                 reportTitles: 'Component,E2E,RealWorld API,RealWorld UI',
                                 keepAll: true, alwaysLinkToLastBuild: true, allowMissing: true])
            publishHTML(target: [reportName: 'Load test report', reportDir: 'reports',
                                 reportFiles: 'perf-shop.html,perf-perflab.html,perf-realworld.html',
                                 reportTitles: 'Shop journey,perf-lab,RealWorld',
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
