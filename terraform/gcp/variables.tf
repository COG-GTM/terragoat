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
    condition     = can(regex("^[0-9.]+/[0-9]+$", var.gke_master_authorized_cidr)) && try(cidrsubnet(var.gke_master_authorized_cidr, 0, 0) == var.gke_master_authorized_cidr && cidrnetmask(var.gke_master_authorized_cidr) != "0.0.0.0", false)
    error_message = "The gke_master_authorized_cidr must be an IPv4 network CIDR other than 0.0.0.0/0."
  }
}
