
pipeline {
    agent any

    triggers {
        GenericTrigger(
            genericVariables: [
                [key: 'PR_ACTION', value: '$.action'],
                [key: 'PR_NUMBER', value: '$.pull_request.number'],
                [key: 'PR_HEAD_SHA', value: '$.pull_request.head.sha'],
                [key: 'PR_BASE', value: '$.pull_request.base.ref']
            ],
            causeString: 'GitHub PR #$PR_NUMBER',
            tokenCredentialId: 'github-webhook-token',
            printContributedVariables: false,
            printPostContent: false,
            regexpFilterText: '$PR_ACTION',
            regexpFilterExpression:
                '^(opened|synchronize|reopened|ready_for_review)$'
        )
    }

    environment {
        GH_REPO = 'MrityunjayGupta1/my-application'
        GH_API = 'https://api.github.com'
        APP_URL = 'http://127.0.0.1:5000'
    }

    stages {

        stage('Validate PR Event') {
            steps {
                script {
                    if (!env.PR_NUMBER?.trim() ||
                        !env.PR_HEAD_SHA?.trim()) {
                        error('Missing PR number or commit SHA.')
                    }

                    echo "Evaluating PR #${env.PR_NUMBER}"
                    echo "Commit: ${env.PR_HEAD_SHA}"
                }
            }
        }

        stage('Fetch Application Code') {
            steps {
                dir('source') {
                    deleteDir()

                    script {
                        checkout([
                            $class: 'GitSCM',
                            branches: [[
                                name: "refs/remotes/origin/pr/${env.PR_NUMBER}"
                            ]],
                            userRemoteConfigs: [[
                                url: "https://github.com/${env.GH_REPO}.git",
                                credentialsId: 'github-read',
                                refspec: '+refs/pull/*/head:refs/remotes/origin/pr/*'
                            ]]
                        ])

                        def fetchedSHA = sh(
                            script: 'git rev-parse HEAD',
                            returnStdout: true
                        ).trim()

                        echo "Fetched commit: ${fetchedSHA}"

                        if (fetchedSHA != env.PR_HEAD_SHA) {
                            error('PR commit SHA mismatch.')
                        }
                    }
                }
            }
        }

        stage('Install Dependencies') {
            steps {
                sh '''
                    python3 -m venv .venv
                    .venv/bin/python -m pip install --upgrade pip
                    .venv/bin/pip install -r source/requirements.txt
                '''
            }
        }

        stage('Start Application') {
            steps {
                dir('source') {
                    sh '''
                        echo "Starting PR application..."

                        nohup "$WORKSPACE/.venv/bin/python" app.py \
                            > "$WORKSPACE/application.log" 2>&1 &

                        echo $! > app.pid
                    '''
                }

                script {
                    def ready = false

                    for (int i = 0; i < 30; i++) {
                        def result = sh(
                            script: """
                                curl -s -o /dev/null -w '%{http_code}' \
                                '${env.APP_URL}/health'
                            """,
                            returnStdout: true
                        ).trim()

                        if (result == '200') {
                            ready = true
                            break
                        }

                        sleep(time: 1, unit: 'SECONDS')
                    }

                    if (!ready) {
                        sh 'cat application.log || true'
                        error('Application failed to start or health check timed out.')
                    }

                    echo 'Application started successfully.'
                }
            }
        }

        stage('Execute Live Evaluation') {
            steps {
                script {
                    sh 'rm -rf evaluation-results'

                    def exitCode = sh(
                        script: '.venv/bin/python evaluator.py "$APP_URL"',
                        returnStatus: true
                    )

                    if (!fileExists('evaluation-results/report.json')) {
                        error('Live evaluation report was not generated.')
                    }

                    env.EVALUATION_SCORE = sh(
                        script: "python3 -c \"import json; print(json.load(open('evaluation-results/report.json'))['score'])\"",
                        returnStdout: true
                    ).trim()

                    if (!(env.EVALUATION_SCORE ==~ /^[0-9]+$/)) {
                        error("Invalid evaluation score: ${env.EVALUATION_SCORE}")
                    }

                    def score = env.EVALUATION_SCORE.toInteger()

                    if (score < 0 || score > 100) {
                        error("Invalid score range: ${score}")
                    }

                    archiveArtifacts(
                        artifacts: 'evaluation-results/report.json,application.log',
                        fingerprint: true
                    )

                    echo "Live Evaluation Score: ${score}/100"

                    if (exitCode != 0) {
                        echo 'One or more live tests failed.'
                    }
                }
            }
        }

        stage('Stop Application') {
            steps {
                sh '''
                    if [ -f source/app.pid ]; then
                        kill "$(cat source/app.pid)" 2>/dev/null || true
                        rm -f source/app.pid
                    fi
                '''
            }
        }

        stage('Approve and Merge PR') {
            when {
                expression {
                    env.EVALUATION_SCORE?.isInteger() &&
                    env.EVALUATION_SCORE.toInteger() >= 70
                }
            }

            steps {
                withCredentials([
                    string(
                        credentialsId: 'github-api-token',
                        variable: 'GH_TOKEN'
                    )
                ]) {
                    sh '''
                        set +x

                        curl --fail-with-body -sS \
                          -X POST \
                          -H "Authorization: Bearer $GH_TOKEN" \
                          -H "Accept: application/vnd.github+json" \
                          -H "X-GitHub-Api-Version: 2022-11-28" \
                          "$GH_API/repos/$GH_REPO/pulls/$PR_NUMBER/reviews" \
                          -d '{"event":"APPROVE","body":"Live application evaluation passed. Score is 70 or above."}'

                        curl --fail-with-body -sS \
                          -X PUT \
                          -H "Authorization: Bearer $GH_TOKEN" \
                          -H "Accept: application/vnd.github+json" \
                          -H "X-GitHub-Api-Version: 2022-11-28" \
                          "$GH_API/repos/$GH_REPO/pulls/$PR_NUMBER/merge" \
                          -d '{"merge_method":"squash"}'
                    '''
                }

                echo 'PR approved and squash merge requested.'
            }
        }

        stage('Reject PR') {
            when {
                expression {
                    env.EVALUATION_SCORE?.isInteger() &&
                    env.EVALUATION_SCORE.toInteger() < 70
                }
            }

            steps {
                withCredentials([
                    string(
                        credentialsId: 'github-api-token',
                        variable: 'GH_TOKEN'
                    )
                ]) {
                    sh '''
                        set +x

                        curl --fail-with-body -sS \
                          -X POST \
                          -H "Authorization: Bearer $GH_TOKEN" \
                          -H "Accept: application/vnd.github+json" \
                          -H "X-GitHub-Api-Version: 2022-11-28" \
                          "$GH_API/repos/$GH_REPO/pulls/$PR_NUMBER/reviews" \
                          -d '{"event":"REQUEST_CHANGES","body":"Live application evaluation failed. Minimum required score: 70."}'
                    '''
                }

                error("PR rejected. Live evaluation score: ${env.EVALUATION_SCORE}")
            }
        }
    }

    post {
        always {
            sh '''
                if [ -f source/app.pid ]; then
                    kill "$(cat source/app.pid)" 2>/dev/null || true
                    rm -f source/app.pid
                fi
            '''
            echo 'Live evaluation pipeline completed.'
        }
    }
}
