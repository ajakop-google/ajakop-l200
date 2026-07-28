variable "project_id" {
  type        = string
  description = "The GCP project ID"
}

variable "region" {
  type        = string
  description = "The GCP region to deploy resources"
  default     = "us-central1"
}

variable "gemini_api_key" {
  type        = string
  description = "API Key for Gemini"
  sensitive   = true
}

variable "story_writer_api_key" {
  type        = string
  description = "API Key for simulated Story Writer"
  sensitive   = true
}
