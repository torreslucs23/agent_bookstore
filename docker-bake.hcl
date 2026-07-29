group "default" {
  targets = ["farol-back"]
}

target "farol-back" {
  context = "."
  dockerfile = "Dockerfile"
  platforms = [
    "linux/amd64",
    "linux/arm64"
  ]
  tags = [
    "686717197737.dkr.ecr.us-east-1.amazonaws.com/farol-back:homol"
  ]
}