import os
from pathlib import Path
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status

from app.models.project import Project
from app.schemas.project import ProjectCreate, ProjectUpdate


def scan_directory(path: str) -> dict:
    """
    Escanea un directorio y devuelve un árbol de archivos/directorios.
    Solo profundiza 2 niveles (raíz + subdirectorios inmediatos).

    Estructura retornada:
    {
        "files": ["archivo1.py", "archivo2.txt", ...],
        "directories": {
            "subdir1": {
                "files": ["a.py", "b.js"],
                "directories": {}
            },
            ...
        }
    }
    """
    root = Path(path)
    if not root.exists():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"El directorio '{path}' no existe en el sistema de archivos"
        )
    if not root.is_dir():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"'{path}' no es un directorio"
        )

    def _scan(directory: Path, depth: int = 0) -> dict:
        tree = {"files": [], "directories": {}}
        try:
            for entry in sorted(directory.iterdir()):
                # Ignorar archivos ocultos y __pycache__
                if entry.name.startswith(".") or entry.name == "__pycache__":
                    continue
                if entry.is_file():
                    tree["files"].append(entry.name)
                elif entry.is_dir() and depth < 2:
                    tree["directories"][entry.name] = _scan(entry, depth + 1)
        except PermissionError:
            pass
        return tree

    return _scan(root)


def file_exists_in_tree(file_tree: dict, file_path: str) -> bool:
    """
    Verifica si un archivo relativo existe en el árbol escaneado.
    Soporta paths como "src/main.py" o simplemente "main.py".
    """
    parts = Path(file_path).parts
    if len(parts) == 1:
        return parts[0] in file_tree.get("files", [])
    elif len(parts) > 1:
        current = file_tree.get("directories", {})
        for part in parts[:-1]:
            if part not in current:
                return False
            current = current[part].get("directories", {})
        # El último nivel
        parent = file_tree.get("directories", {})
        for part in parts[:-1]:
            parent = parent.get(part, {})
        return parts[-1] in parent.get("files", [])
    return False


class ProjectService:

    @staticmethod
    async def create(db: AsyncSession, data: ProjectCreate, owner_id: int) -> Project:
        # El nombre del proyecto es el basename del directorio
        name = Path(data.path).name or data.path
        file_tree = scan_directory(data.path)

        project = Project(
            name=name,
            path=data.path,
            file_tree=file_tree,
            owner_id=owner_id,
        )
        db.add(project)
        await db.flush()
        await db.refresh(project)
        return project

    @staticmethod
    async def get_by_id(db: AsyncSession, project_id: int) -> Project | None:
        result = await db.execute(select(Project).where(Project.id == project_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_owner(db: AsyncSession, owner_id: int) -> list[Project]:
        result = await db.execute(
            select(Project).where(Project.owner_id == owner_id).order_by(Project.created_at.desc())
        )
        return list(result.scalars().all())

    @staticmethod
    async def update(db: AsyncSession, project: Project, data: ProjectUpdate) -> Project:
        project.name = data.name
        await db.flush()
        await db.refresh(project)
        return project

    @staticmethod
    async def refresh_file_tree(db: AsyncSession, project: Project) -> Project:
        """Re-escanea el directorio y actualiza el file_tree."""
        project.file_tree = scan_directory(project.path)
        await db.flush()
        await db.refresh(project)
        return project

    @staticmethod
    async def delete(db: AsyncSession, project: Project) -> None:
        await db.delete(project)
        await db.flush()

    @staticmethod
    def check_ownership(project: Project, user_id: int) -> None:
        if project.owner_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permiso para acceder a este proyecto"
            )
