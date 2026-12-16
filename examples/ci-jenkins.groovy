pipeline {
  agent any
  stages {
    stage('CodeOwnersCheck') {
      steps { sh 'pip install -e . pytest && pytest -q' }
    }
  }
}
