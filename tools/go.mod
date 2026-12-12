module github.com/leniva-ab/agent-hub/tools

go 1.27.5

toolchain go1.27.5

require (
	github.com/agent-ecosystem/skill-validator v1.5.6
	github.com/go-task/task/v3 v3.55.0
)

tool (
	github.com/agent-ecosystem/skill-validator/cmd/skill-validator
	github.com/go-task/task/v3/cmd/task
)
