# Terraform configuration to simulate deployment environment
# This is a template and may need adaptation for specific providers.

provider "google" {
  project = var.project_id
  region  = var.region
}

# Simulated Google Cloud Secret Manager resources
resource "google_secret_manager_secret" "story_writer_api_key" {
  secret_id = "story_writer_api_key"
  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_version" "story_writer_api_key_version" {
  secret      = google_secret_manager_secret.story_writer_api_key.id
  secret_data = var.story_writer_api_key
}

resource "google_secret_manager_secret" "gemini_api_key" {
  secret_id = "gemini_api_key"
  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_version" "gemini_api_key_version" {
  secret      = google_secret_manager_secret.gemini_api_key.id
  secret_data = var.gemini_api_key
}

# Deployment to Google Cloud Run
resource "google_cloud_run_service" "plot_agent" {
  name     = "plot-agent-service"
  location = var.region

  template {
    spec {
      containers {
        image = "gcr.io/${var.project_id}/plot-agent:latest" # Placeholder image

        env {
          name = "GEMINI_API_KEY"
          value_from {
            secret_key_ref {
              name = google_secret_manager_secret.gemini_api_key.secret_id
              key  = "latest"
            }
          }
        }
        env {
          name = "STORY_WRITER_API_KEY"
          value_from {
            secret_key_ref {
              name = google_secret_manager_secret.story_writer_api_key.secret_id
              key  = "latest"
            }
          }
        }
      }
    }
  }

  traffic {
    percent         = 100
    latest_revision = true
  }
}
