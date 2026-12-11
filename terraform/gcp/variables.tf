variable "credentials_path" {
  type        = string
  description = "Path to credentials file"
}

variable "project" {
  type        = string
  description = "The GCP project to be deployed to"
}

variable "region" {
  default = "us-central1"
  type    = string
}

variable "environment" {
  default     = "dev"
  description = "The environment name"
}

variable "location" {
  default = "us-central1c"
  type    = string
}

variable "gke_master_authorized_cidr" {
  default     = "10.0.0.0/24"
  type        = string
  description = "Trusted private CIDR allowed to reach the GKE control plane"

  validation {
    condition     = can(cidrhost(var.gke_master_authorized_cidr, 0)) && try(tonumber(split("/", var.gke_master_authorized_cidr)[1]) > 0, false)
    error_message = "gke_master_authorized_cidr must be a valid CIDR and must not be 0.0.0.0/0."
  }
}
