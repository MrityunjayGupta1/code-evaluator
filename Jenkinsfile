
pipeline {

    agent any

    triggers {
        GenericTrigger(
            genericVariables: [
                [key: 'PR_ACTION',
                 value: '$.action'],

                [key: 'PR_NUMBER',
                 value: '$.pull_request.number'],

                [key: 'PR_HEAD_SHA',
                 value: '$.pull_request.head.sha'],

                [key: 'PR_BASE',
                 value: '$.pull_request.base.ref']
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
                    if (!env.PR_NUMBER?.trim()) {
                        error('Missing PR number. Check webhook configuration.')
                    }

                    echo "Evaluating PR #${env.PR_NUMBER}"
                    echo "Commit: ${env.PR_HEAD_SHA}"
                }
            }
        }

       
stage('Fetch Application Code') {
    steps {
        dir('source') {
            checkout([
                $class: 'GitSCM',
                branches: [[
                    name: "refs/remotes/origin/pr/${env.PR_NUMBER}"
                ]],
                userRemoteConfigs: [[
                    url: "https://github.com/${env.GH_REPO}.git",
                    credentialsId: 'github-read',
                    refspec: '+refs/pull/*/head:refs/remotes/origin/pr/*'
                ]],
                extensions: [
                    [$class: 'CleanBeforeCheckout']
                ]
            ])
        }
    }
}


stage('Fetch Evaluation Script') {
    steps {
        script {
            echo "Evaluation script is provided by Repository 2."
            sh '''
                test -f "$WORKSPACE/evaluator.py"
            '''
        }
    }
}

        stage('Execute Evaluation') {
            steps {
                script {
                    def exitCode = sh(
                        script: 'python3 evaluator.py source',
                        returnStatus: true
                    )

                    env.EVALUATION_SCORE = sh(
                        script: "python3 -c \"import json; print(json.load(open('evaluation-results/report.json'))['score'])\"",
                        returnStdout: true
                    ).trim()

                    echo "Evaluation Score: ${env.EVALUATION_SCORE}/100"

                    archiveArtifacts(
                        artifacts: 'evaluation-results/report.json',
                        fingerprint: true
                    )

                    if (exitCode != 0) {
                        echo 'Evaluation failed.'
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
                          "$GH_API/repos/$GH_REPO/pulls/$PR_NUMBER/reviews" \
                          -d '{"event":"APPROVE","body":"Automated evaluation passed."}'

                        curl --fail-with-body -sS \
                          -X PUT \
                          -H "Authorization: Bearer $GH_TOKEN" \
                          -H "Accept: application/vnd.github+json" \
                          "$GH_API/repos/$GH_REPO/pulls/$PR_NUMBER/merge" \
                          -d '{"merge_method":"squash"}'
                    '''

                    echo 'PR approved and merge requested.'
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
                          "$GH_API/repos/$GH_REPO/pulls/$PR_NUMBER/reviews" \
                          -d '{"event":"REQUEST_CHANGES","body":"Automated evaluation failed. Minimum required score: 70."}'
                    '''

                    error(
                        "PR blocked. Evaluation score: ${env.EVALUATION_SCORE}"
                    )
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
