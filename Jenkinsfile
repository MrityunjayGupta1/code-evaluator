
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
                        echo "Fetching PR #${env.PR_NUMBER} from ${env.GH_REPO}"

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
                            error('PR commit SHA mismatch. Please trigger a new build.')
                        }
                    }
                }
            }
        }

        stage('Fetch Evaluation Script') {
            steps {
                echo 'Checking evaluator from Repository 2.'

                sh '''
                    test -f "$WORKSPACE/evaluator.py"
                '''
            }
        }

        stage('Execute Evaluation') {
            steps {
                script {
                    sh 'rm -rf evaluation-results'

                    def exitCode = sh(
                        script: 'python3 evaluator.py source',
                        returnStatus: true
                    )

                    if (exitCode != 0) {
                        error("Evaluator execution failed with exit code ${exitCode}")
                    }

                    if (!fileExists('evaluation-results/report.json')) {
                        error('Evaluation report was not generated.')
                    }

                    // Read the score from the JSON report
                    env.EVALUATION_SCORE = sh(
                        script: "python3 -c \"import json; print(json.load(open('evaluation-results/report.json'))['score'])\"",
                        returnStdout: true
                    ).trim()

                    // Validate that the score contains only digits
                    if (!(env.EVALUATION_SCORE ==~ /^[0-9]+$/)) {
                        error("Invalid evaluation score: ${env.EVALUATION_SCORE}")
                    }

                    // Convert score into an integer
                    def score = env.EVALUATION_SCORE.toInteger()

                    // Validate score range
                    if (score < 0 || score > 100) {
                        error("Evaluation score out of range: ${score}")
                    }

                    echo "Evaluation Score: ${score}/100"

                    archiveArtifacts(
                        artifacts: 'evaluation-results/report.json',
                        fingerprint: true
                    )

                    if (score >= 70) {
                        echo 'Evaluation PASSED.'
                    } else {
                        echo 'Evaluation FAILED. Minimum required score is 70.'
                    }
                }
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
                          -d '{"event":"APPROVE","body":"Automated evaluation passed. Score is 70 or above."}'

                        curl --fail-with-body -sS \
                          -X PUT \
                          -H "Authorization: Bearer $GH_TOKEN" \
                          -H "Accept: application/vnd.github+json" \
                          -H "X-GitHub-Api-Version: 2022-11-28" \
                          "$GH_API/repos/$GH_REPO/pulls/$PR_NUMBER/merge" \
                          -d '{"merge_method":"squash"}'
                    '''

                    echo 'PR approved and squash merge requested.'
                }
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
                          -d '{"event":"REQUEST_CHANGES","body":"Automated evaluation failed. Minimum required score: 70."}'
                    '''

                    error("PR rejected. Evaluation score: ${env.EVALUATION_SCORE}")
                }
            }
        }
    }

    post {
        always {
            echo 'Evaluation pipeline completed.'
        }
    }
}
