"""
CodeCommit PR Creator
Crea un Pull Request en AWS CodeCommit agregando una línea al application.yml de test.

Requisitos:
    pip install boto3 gitpython

Configuración AWS:
    Asegúrate de tener configuradas tus credenciales AWS (~/.aws/credentials)
    o las variables de entorno AWS_ACCESS_KEY_ID y AWS_SECRET_ACCESS_KEY
"""

import subprocess
import sys
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
import argparse


def check_dependencies():
    """Verifica e instala dependencias necesarias."""
    try:
        import boto3
        import git
    except ImportError:
        print("Instalando dependencias...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "boto3", "gitpython"])
        print("Dependencias instaladas correctamente.\n")


def parse_repo_url(repo_url: str) -> tuple[str, str]:
    """Extrae la región y nombre del repositorio de la URL de CodeCommit."""
    # https://git-codecommit.us-east-1.amazonaws.com/v1/repos/ms-beneficiary
    parts = repo_url.replace("https://", "").split("/")
    region = parts[0].split(".")[1]  # us-east-1
    repo_name = parts[-1]  # ms-beneficiary
    return region, repo_name


def find_application_yml(repo_path: Path) -> Path | None:
    """Busca el application.yml dentro del paquete test."""
    possible_paths = [
        repo_path / "src" / "test" / "resources" / "application.yml",
        repo_path / "src" / "test" / "resources" / "application.yaml",
        repo_path / "src" / "test" / "resources" / "config" / "application.yml",
        repo_path / "src" / "test" / "resources" / "config" / "application.yaml",
    ]
    
    for path in possible_paths:
        if path.exists():
            return path
    
    # Búsqueda recursiva en test
    test_resources = repo_path / "src" / "test" / "resources"
    if test_resources.exists():
        for yml_file in test_resources.rglob("application.yml"):
            return yml_file
        for yml_file in test_resources.rglob("application.yaml"):
            return yml_file
    
    return None


def add_comment_line(file_path: Path) -> str:
    """Agrega una línea de comentario al application.yml."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    comment_line = f"# PR trigger - {timestamp}\n"
    
    content = file_path.read_text(encoding="utf-8")
    new_content = comment_line + content
    file_path.write_text(new_content, encoding="utf-8")
    
    return comment_line.strip()


def create_pr(
    repo_url: str,
    source_branch: str,
    target_branch: str,
    pr_title: str | None = None,
    pr_description: str | None = None
):
    """
    Crea un Pull Request en CodeCommit.
    
    Args:
        repo_url: URL del repositorio CodeCommit
        source_branch: Rama desde la cual se crea el PR (nueva rama con cambios)
        target_branch: Rama destino del PR (rama padre)
        pr_title: Título del PR (opcional)
        pr_description: Descripción del PR (opcional)
    """
    import boto3
    import git
    
    region, repo_name = parse_repo_url(repo_url)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    new_branch_name = f"pr-trigger/{source_branch}-{timestamp}"
    
    print(f"\n{'='*60}")
    print(f"CodeCommit PR Creator")
    print(f"{'='*60}")
    print(f"Repositorio: {repo_name}")
    print(f"Región: {region}")
    print(f"Rama origen: {source_branch}")
    print(f"Rama destino: {target_branch}")
    print(f"Nueva rama: {new_branch_name}")
    print(f"{'='*60}\n")
    
    # Crear directorio temporal
    temp_dir = tempfile.mkdtemp()
    repo_path = Path(temp_dir) / repo_name
    
    try:
        # Clonar repositorio
        print(f"[1/6] Clonando repositorio...")
        repo = git.Repo.clone_from(
            repo_url,
            repo_path,
            branch=source_branch
        )
        print(f"      ✓ Repositorio clonado en {repo_path}")
        
        # Crear nueva rama
        print(f"\n[2/6] Creando rama {new_branch_name}...")
        new_branch = repo.create_head(new_branch_name)
        new_branch.checkout()
        print(f"      ✓ Rama creada y checkout realizado")
        
        # Buscar application.yml
        print(f"\n[3/6] Buscando application.yml en test...")
        yml_path = find_application_yml(repo_path)
        
        if not yml_path:
            raise FileNotFoundError(
                "No se encontró application.yml en src/test/resources. "
                "Verifica la estructura del proyecto."
            )
        
        relative_path = yml_path.relative_to(repo_path)
        print(f"      ✓ Encontrado: {relative_path}")
        
        # Modificar archivo
        print(f"\n[4/6] Agregando línea al archivo...")
        added_line = add_comment_line(yml_path)
        print(f"      ✓ Línea agregada: {added_line}")
        
        # Commit
        print(f"\n[5/6] Realizando commit...")
        repo.index.add([str(relative_path)])
        commit_message = f"chore: PR trigger - {timestamp}"
        repo.index.commit(commit_message)
        print(f"      ✓ Commit realizado: {commit_message}")
        
        # Push
        print(f"\n[6/6] Pushing rama al remoto...")
        origin = repo.remote("origin")
        origin.push(new_branch_name)
        print(f"      ✓ Push completado")
        
        # Crear PR via boto3
        print(f"\n[7/7] Creando Pull Request...")
        codecommit = boto3.client("codecommit", region_name=region)
        
        pr_title = pr_title or f"PR Trigger desde {source_branch}"
        pr_description = pr_description or (
            f"Pull Request generado automáticamente.\n\n"
            f"- Rama origen: {new_branch_name}\n"
            f"- Rama destino: {target_branch}\n"
            f"- Archivo modificado: {relative_path}\n"
            f"- Timestamp: {timestamp}"
        )
        
        response = codecommit.create_pull_request(
            title=pr_title,
            description=pr_description,
            targets=[
                {
                    "repositoryName": repo_name,
                    "sourceReference": new_branch_name,
                    "destinationReference": target_branch
                }
            ]
        )
        
        pr_id = response["pullRequest"]["pullRequestId"]
        pr_url = (
            f"https://{region}.console.aws.amazon.com/codesuite/codecommit/"
            f"repositories/{repo_name}/pull-requests/{pr_id}"
        )
        
        print(f"      ✓ Pull Request creado exitosamente!")
        print(f"\n{'='*60}")
        print(f"RESULTADO")
        print(f"{'='*60}")
        print(f"PR ID: {pr_id}")
        print(f"URL: {pr_url}")
        print(f"{'='*60}\n")
        
        return {
            "pr_id": pr_id,
            "pr_url": pr_url,
            "branch": new_branch_name,
            "file_modified": str(relative_path)
        }
        
    finally:
        # Limpiar directorio temporal
        shutil.rmtree(temp_dir, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(
        description="Crea un PR en CodeCommit agregando una línea al application.yml de test",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de uso:
  python codecommit_pr_creator.py ms-beneficiary develop
  python codecommit_pr_creator.py ms-beneficiary main --title "Mi PR"
  python codecommit_pr_creator.py ms-customer feature/xyz --title "Fix" --desc "Descripción"
        """
    )
    
    parser.add_argument(
        "repo_name",
        help="Nombre del microservicio (ej: ms-beneficiary)"
    )
    
    parser.add_argument(
        "target_branch",
        help="Rama destino/padre del PR (ej: develop, main)"
    )
    
    parser.add_argument(
        "--source-branch", "-s",
        default=None,
        help="Rama origen (por defecto igual a target_branch)"
    )
    
    parser.add_argument(
        "--title", "-t",
        default=None,
        help="Título del PR (opcional)"
    )
    
    parser.add_argument(
        "--description", "-d",
        default=None,
        help="Descripción del PR (opcional)"
    )
    
    parser.add_argument(
        "--base-url",
        default="https://git-codecommit.us-east-1.amazonaws.com/v1/repos",
        help="URL base de CodeCommit (por defecto us-east-1)"
    )
    
    args = parser.parse_args()
    
    # Verificar dependencias
    check_dependencies()
    
    # Construir URL completa
    repo_url = f"{args.base_url}/{args.repo_name}"
    source_branch = args.source_branch or args.target_branch
    
    try:
        result = create_pr(
            repo_url=repo_url,
            source_branch=source_branch,
            target_branch=args.target_branch,
            pr_title=args.title,
            pr_description=args.description
        )
        
        print("✅ Proceso completado exitosamente!")
        return 0
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())