output "service_url" {
  description = "The URL of the deployed Cloud Run service"
  value       = google_cloud_run_service.plot_agent.status[0].url
}

output "story_writer_secret_id" {
  description = "The ID of the Story Writer API Key secret"
  value       = google_secret_manager_secret.story_writer_api_key.secret_id
}

output "gemini_secret_id" {
  description = "The ID of the Gemini API Key secret"
  value       = google_secret_manager_secret.gemini_api_key.secret_id
}
