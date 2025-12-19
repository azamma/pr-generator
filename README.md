# CodeCommit PR Generator

## Overview
This project provides a Python script (`dummy-pr.py`) designed to automate the creation of Pull Requests (PRs) in AWS CodeCommit. It's particularly useful for triggering CI/CD pipelines or for development workflows that require automated PR generation. The script streamlines the process by programmatically modifying a file, committing the change, pushing to a new branch, and finally creating a PR.

## Features
-   **Automated PR Creation:** Generates a CodeCommit Pull Request with a single command.
-   **File Modification:** Automatically adds a unique comment line to an `application.yml` file (or `application.yaml`) within the `src/test/resources` directory.
-   **Branch Management:** Creates a new branch for each PR, ensuring a clean history.
-   **Configurable:** Allows specifying the repository, target branch, source branch, and PR title/description.

## Prerequisites
Before you begin, ensure you have the following installed:
-   **Python 3.x**
-   **Git**
-   **AWS CLI configured:** Your AWS credentials must be set up (e.g., via `~/.aws/credentials` or environment variables `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`).

## Installation & Setup
The script handles its Python dependencies automatically. When you run it for the first time, it will check for and install `boto3` and `GitPython` if they are not already present.

## Usage

To generate a Pull Request, run the `dummy-pr.py` script with the required arguments:

```bash
python dummy-pr.py <repo_name> <target_branch> [options]
```

### Arguments

-   `<repo_name>`: The name of your AWS CodeCommit repository (e.g., `my-microservice-repo`).
-   `<target_branch>`: The destination branch for your Pull Request (e.g., `develop`, `main`).

### Options

-   `-s`, `--source-branch`: (Optional) The base branch from which the new feature branch will be created. Defaults to `<target_branch>`.
-   `-t`, `--title`: (Optional) The title for the new Pull Request.
-   `-d`, `--description`: (Optional) A detailed description for the Pull Request.
-   `--base-url`: (Optional) The base URL for your CodeCommit repositories. Defaults to `https://git-codecommit.us-east-1.amazonaws.com/v1/repos`.

### Examples

**Basic usage, creating a PR to `develop` from a new branch based on `develop`:**
```bash
python dummy-pr.py my-service-repo develop
```

**Creating a PR with a custom title and description:**
```bash
python dummy-pr.py another-service main -t "Automated CI Trigger" -d "This PR was automatically generated to trigger a build."
```

**Specifying a different source branch:**
```bash
python dummy-pr.py feature-service develop -s feature/my-new-feature -t "Feature branch PR"
```