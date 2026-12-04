// Declarative pipeline: starts the apps under test, runs the test stages, then load tests with a
// performance gate. Reports are published either way.
//
// Test stages follow tests/<stage>/<app>/: each leaf folder is a parallel branch and runs as its
// own pytest process with its own number of workers, so one folder's workers never pick up
// another folder's tests.

// Runs one test folder. Reports are named after it: reports/<report>-junit.xml, .html, -jira.json.
// pytest exit codes: 0 = all passed, 1 = some tests failed, 5 = no tests selected (e.g. smoke run
// on a folder without smoke tests), anything else = the run itself broke.
// Failed tests mark the build UNSTABLE (yellow) through the junit step. A broken run is an error.
def runPytest(String folder, String report, String extra = '') {
    String marker = params.SUITE == 'smoke' ? '-m smoke' : ''
    int status = sh(returnStatus: true, script: "uv run pytest ${folder} ${marker} ${extra} " +
        "--junitxml=reports/${report}-junit.xml --html=reports/${report}.html --self-contained-html " +
        "--jira-results=reports/${report}-jira.json")
    if (status == 5) {
        echo "No tests selected in ${folder}"
    } else if (status > 1) {
        error("pytest could not run ${folder} (exit code ${status})")
    }
}

// Browser options for the UI folders: base URL, and traces + screenshots kept for failed tests.
String uiArgs(String report) {
    return "--base-url \"\$BASE_URL\" --tracing retain-on-failure --screenshot only-on-failure --output test-results/${report}"
}

// One Locust run. The scenario (load / stress), users and duration come from the env vars
// PERF_SCENARIO, PERF_USERS, PERF_DURATION, which Jenkins sets from the build parameters.
def runLocust(String journey, String host, String report, String failRatio) {
    sh """
        export PERF_SCENARIO="\${PERF_SCENARIO:-load}"
        uv run locust -f perf/journeys/${journey}.py --host "${host}" --headless --only-summary \\
            --p95-ms "\${P95_MS:-500}" --max-fail-ratio ${failRatio} \\
            --html reports/${report}.html --csv reports/${report}
    """
}

pipeline {
    agent any

    options {
        timestamps()
        timeout(time: 45, unit: 'MINUTES')  // a stress run takes ~4 min per journey
        buildDiscarder(logRotator(numToKeepStr: '20'))
        disableConcurrentBuilds()
    }

    parameters {
        choice(name: 'SUITE', choices: ['all', 'smoke'], description: 'smoke = only tests marked @pytest.mark.smoke')
        booleanParam(name: 'RUN_PERF', defaultValue: true, description: 'Run the Locust load tests')
        choice(name: 'PERF_SCENARIO', choices: ['load', 'stress'], description: 'load: ramp up, hold, ramp down. stress: 1x to 4x users, then recovery (see perf/scenarios.py)')
        string(name: 'PERF_USERS', defaultValue: '20', description: 'Normal load in simulated users (1x)')
        string(name: 'PERF_DURATION', defaultValue: '', description: 'Duration of each journey run, e.g. 90s, 5m. Empty = the scenario default (load 1m, stress 4m)')
        string(name: 'P95_MS', defaultValue: '500', description: 'Fail if the 95th percentile response time is above this (ms)')
    }

    environment {
        // One Docker network and Compose project per build, so builds never clash with each other
        // or with the stack you run on your machine.
        QA_NETWORK           = "qa-ci-${env.BUILD_NUMBER}"
        COMPOSE_PROJECT_NAME = "qa-ci-${env.BUILD_NUMBER}"
        COMPOSE_FILES        = '-f docker-compose.yml -f docker-compose.ci.yml'

        // Service names on that network (Jenkins joins it in "Start apps").
        // STORE_URL / ADMIN_URL / CONDUIT_URL are read by the qa library's settings (src/qa/utils/config.py).
        STORE_URL   = 'http://perf-lab:8001/store'
        ADMIN_URL   = 'http://perf-lab:8001/admin'
        CONDUIT_URL = 'http://backend:8000/api'
        BASE_URL    = 'http://frontend'
        PERF_HOST   = 'http://perf-lab:8001'
        RW_HOST     = 'http://backend:8000'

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
            parallel {
                stage('Shop')          { steps { script { runPytest('tests/component/shop', 'component-shop', '-n auto') } } }
                stage('RealWorld API') { steps { script { runPytest('tests/component/realworld/api', 'component-realworld-api', '-n 4') } } }
                stage('RealWorld UI')  { steps { script { runPytest('tests/component/realworld/ui', 'component-realworld-ui', "-n 2 ${uiArgs('component-realworld-ui')}") } } }
            }
        }

        stage('E2E') {
            parallel {
                stage('Shop')          { steps { script { runPytest('tests/e2e/shop', 'e2e-shop', '-n 2') } } }
                stage('RealWorld API') { steps { script { runPytest('tests/e2e/realworld/api', 'e2e-realworld-api', '-n 2') } } }
                stage('RealWorld UI')  { steps { script { runPytest('tests/e2e/realworld/ui', 'e2e-realworld-ui', uiArgs('e2e-realworld-ui')) } } }
            }
        }

        stage('Performance') {
            // params are empty on a job's very first build (Jenkins learns them from this file),
            // so treat "not set" as "run"; runLocust gives the env vars defaults too.
            when { expression { params.RUN_PERF != false } }
            steps {
                // Unlike failed tests, a missed threshold fails the build (red): a performance gate.
                // With PERF_SCENARIO=stress the thresholds apply to the recovery stage (perf/thresholds.py).
                script {
                    runLocust('shop_purchase', env.PERF_HOST, 'perf-shop', '0.01')
                    runLocust('perflab', env.PERF_HOST, 'perf-perflab', '0.05')
                    runLocust('realworld', env.RW_HOST, 'perf-realworld', '0.01')
                }
            }
        }
    }

    post {
        always {
            junit testResults: 'reports/*-junit.xml', allowEmptyResults: true
            archiveArtifacts artifacts: 'reports/**, test-results/**', allowEmptyArchive: true
            publishHTML(target: [reportName: 'Test report', reportDir: 'reports',
                                 reportFiles: 'component-shop.html,component-realworld-api.html,component-realworld-ui.html,' +
                                              'e2e-shop.html,e2e-realworld-api.html,e2e-realworld-ui.html',
                                 reportTitles: 'Component: shop,Component: RealWorld API,Component: RealWorld UI,' +
                                               'E2E: shop,E2E: RealWorld API,E2E: RealWorld UI',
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
