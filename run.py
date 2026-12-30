"""
run.py — единая точка входа (v15).
"""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
SAMPLES_DIR = ROOT / "samples"
REPORTS_DIR = ROOT / "reports"

def _ensure_dirs():
    for d in (DATA_DIR, SAMPLES_DIR, REPORTS_DIR):
        d.mkdir(exist_ok=True)

def _load_module(name: str):
    sys.path.insert(0, str(ROOT / "src"))
    import importlib
    if name in sys.modules:
        importlib.reload(sys.modules[name])
    return importlib.import_module(name)

def cmd_build(args):
    _ensure_dirs()
    print("=" * 70)
    print("  BUILD: построение базы знаний")
    print("=" * 70)

    md_parser = _load_module("md_parser")
    cleanup = _load_module("cleanup")

    old_cwd = os.getcwd()
    os.chdir(ROOT)
    try:
        print("\n[1/2] Парсинг data/…")
        base = md_parser.parse_directory("data")
        with open("data/parsed_knowledge_base.json", "w", encoding="utf-8") as f:
            json.dump(base, f, ensure_ascii=False, indent=2)
        print(f"      Групп: {len(base)}")
        for g in base:
            print(f"        {g['group']}: {len(g['genes'])} генов")

        print("\n[2/2] Постобработка…")
        cleanup.main()
    finally:
        os.chdir(old_cwd)
    print("\n✅ База знаний готова.")

def _read_file_text(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in (".txt", ".md", ".vcf", ".hl7", ".oru"):
        return path.read_text(encoding="utf-8")
    if ext == ".docx":
        try:
            from docx import Document
        except ImportError:
            print("❌ Нужен пакет python-docx. Установите: pip install python-docx")
            sys.exit(1)
        doc = Document(str(path))
        return "\n".join(p.text for p in doc.paragraphs)
    if ext == ".pdf":
        try:
            import pdfplumber
        except ImportError:
            print("❌ Для PDF нужен pdfplumber. Установите: pip install pdfplumber")
            sys.exit(1)
        with pdfplumber.open(str(path)) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages)
    return ""

def cmd_report(args):
    _ensure_dirs()
    src_path = Path(args.file).resolve()
    if not src_path.exists():
        print(f"❌ Файл не найден: {src_path}")
        sys.exit(1)

    print("=" * 70)
    print(f"  REPORT: {src_path.name}")
    print("=" * 70)

    text = _read_file_text(src_path)
    print(f"Прочитано символов: {len(text)}")

    interpreter = _load_module("interpreter")
    html_report = _load_module("html_report")

    old_cwd = os.getcwd()
    os.chdir(ROOT)
    try:
        from kb_version.errors import InvalidVersionId, SnapshotIntegrityError, VersionNotFound
        from kb_version.report import resolve_report_base
        from dbconfig import knowledge_database_source, knowledge_database_url

        selected_version = getattr(args, "kb_version", None)
        knowledge_url = knowledge_database_url()
        if knowledge_database_source() == "DATABASE_URL":
            print(
                "KNOWLEDGE_DATABASE_URL is unset. "
                "DATABASE_URL is used because GENOMIQ_ENV is not production."
            )
        try:
            resolved = resolve_report_base(
                selected_version,
                database_url=knowledge_url or None,
                json_path="data/parsed_knowledge_base_clean.json",
            )
        except (InvalidVersionId, VersionNotFound, SnapshotIntegrityError) as exc:
            print(f"Knowledge base version: {exc}")
            sys.exit(1)
        base, version_id, snapshot_id, generated_at = resolved[:4]
        snapshot_hash = resolved[4] if len(resolved) > 4 else None
        gene_index = interpreter.build_gene_index(base)
        print(f"Генов в базе: {len(gene_index)}")

        hl7_parser = _load_module("hl7_parser")
        raw_parser = _load_module("raw_parser")
        if hl7_parser.looks_like_hl7(text, str(src_path)):
            patients = hl7_parser.parse_hl7_report(text)
            parser_id = "hl7"
            print("Parser: hl7_parser (HL7 v2 ORU)")
        elif raw_parser.looks_like_raw_lab(text, str(src_path)):
            patients = raw_parser.parse_raw_lab_report(text)
            parser_id = "raw"
            print("Parser: raw_parser (VCF / karyotype / notes)")
        else:
            patients = interpreter.parse_patient_report(text)
            parser_id = "classic"
            print("Parser: parse_patient_report (Ген / Результат)")
        print(f"Генов в отчёте: {len(patients)}")
        for p in patients:
            print(f"  {p['gene']}: {p['result']}")
        print()

        results = [interpreter.interpret_gene(p, gene_index) for p in patients]
        if snapshot_id is None:
            try:
                from genedb.enrich import attach_live_db
                attach_live_db(results)
            except Exception as e:
                print(f"Живая БД генов не подключена: {e}")

        rep = {
            "file": src_path.name,
            "knowledge_base_version_id": version_id,
            "knowledge_base_snapshot_id": snapshot_id,
            "generated_at": generated_at,
            "genes_total": len(results),
            "stats": {
                "matched": sum(1 for r in results if r["status"] == "matched"),
                "matched_annotation_only": sum(1 for r in results if r["status"] == "matched_annotation_only"),
                "no_genotype_match": sum(1 for r in results if r["status"] == "no_genotype_match"),
                "no_table_in_base": sum(1 for r in results if r["status"] == "no_table_in_base"),
                "not_in_knowledge_base": sum(1 for r in results if r["status"] == "not_in_knowledge_base"),
            },
            "results": results,
        }
        from interpretation_manifest import build_interpretation_manifest

        rep["interpretation_manifest"] = build_interpretation_manifest(
            interpreter=interpreter,
            input_path=src_path,
            generated_at=generated_at,
            knowledge_base_version_id=version_id,
            knowledge_base_snapshot_id=snapshot_id,
            knowledge_base_snapshot_hash=snapshot_hash,
            parser_id=parser_id,
            source_root=ROOT,
        )
        if snapshot_id is not None:
            rep["knowledge_base"] = base

        total_green = rep["stats"]["matched"] + rep["stats"]["matched_annotation_only"]
        print(f"  Генов: {rep['genes_total']} | Найдено (зеленых): {total_green} | "
              f"Не сопоставлено: {rep['stats']['no_genotype_match']} | Нет в базе: {rep['stats']['not_in_knowledge_base']}")

        out_json = REPORTS_DIR / f"{src_path.stem}_report.json"
        with open(out_json, "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=2)
        print(f"JSON: {out_json}")

        out_html = REPORTS_DIR / f"{src_path.stem}_report.html"
        html_report.generate_html_report(rep, str(out_html))
        print(f"HTML: {out_html}")

    finally:
        os.chdir(old_cwd)

def cmd_sync(args):
    _ensure_dirs()
    sys.path.insert(0, str(ROOT / "src"))
    from genedb.sync import sync_genes

    symbols = [s.strip() for s in (args.genes or "").split(",") if s.strip()] or None
    sources = [s.strip() for s in (args.sources or "").split(",") if s.strip()] or None
    print("=" * 70)
    print("  SYNC: OMIM / ClinVar / ClinPGx")
    print("=" * 70)
    summary = sync_genes(
        symbols=symbols,
        sources=sources,
        backup_first=not args.no_backup,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def cmd_pg_backup(args):
    sys.path.insert(0, str(ROOT / "src"))
    from pg_backup import PgBackupError, backup_database

    try:
        info = backup_database(args.url, args.output)
    except PgBackupError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(exc.exit_code)
    print(f"PostgreSQL backup written for {info['target']} ({info['bytes']} bytes)")


def cmd_pg_restore(args):
    sys.path.insert(0, str(ROOT / "src"))
    from pg_backup import PgBackupError, restore_database

    try:
        info = restore_database(args.url, args.input, force=args.force)
    except PgBackupError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(exc.exit_code)
    print(f"PostgreSQL backup restored into {info['target']}")


def cmd_backup(args):
    sys.path.insert(0, str(ROOT / "src"))
    from genedb.backup import create_backup, list_backups, restore_backup

    if args.list:
        items = list_backups()
        if not items:
            print("Бэкапов пока нет.")
            return
        for item in items:
            print(f"{item['id']}  {item.get('kind')}  {item.get('created_at')}  {item.get('path')}")
        return
    if args.restore:
        result = restore_backup(args.restore, what=args.what)
        print("Восстановлено:", result)
        return
    meta = create_backup(kind="manual")
    print(f"Создан бэкап {meta['id']}")
    print(f"  путь: {meta['path']}")
    for f in meta.get("files", []):
        print(f"  {f['name']}: {f['bytes']} байт")


def _knowledge_command_url() -> str:
    """Return the knowledge URL for a CLI write. The password is not printed."""
    from dbconfig import (
        knowledge_database_source,
        knowledge_database_url,
        mask_database_url,
        password_is_placeholder,
    )

    url = knowledge_database_url()
    print(f"Knowledge database: {mask_database_url(url) if url else '<empty>'}")
    if knowledge_database_source() == "DATABASE_URL":
        print(
            "KNOWLEDGE_DATABASE_URL is unset. "
            "DATABASE_URL is used because GENOMIQ_ENV is not production."
        )
    if not url or password_is_placeholder(url):
        print("KNOWLEDGE_DATABASE_URL is missing or still uses YOUR_PASSWORD.")
        sys.exit(1)
    return url


def cmd_clinvar_ingest(args):
    sys.path.insert(0, str(ROOT / "src"))
    from clinvar_ingest.pipeline import ingest_clinvar

    print("=" * 70)
    print("  CLINVAR: pathogenic panel variants -> clinvar_staging")
    print("=" * 70)
    url = _knowledge_command_url()
    summary = ingest_clinvar(
        database_url=url,
        source=args.source,
        chunksize=args.chunksize,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def cmd_cpic_ingest(args):
    import asyncio

    sys.path.insert(0, str(ROOT / "src"))
    from cpic_ingest.pipeline import ingest_cpic

    print("=" * 70)
    print("  CPIC: guidelines and recommendations -> cpic_guideline / cpic_recommendation")
    print("=" * 70)
    url = _knowledge_command_url()
    summary = asyncio.run(ingest_cpic(database_url=url))
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def cmd_orchestrate(args):
    sys.path.insert(0, str(ROOT / "src"))
    from orchestration.flows import deployment_specs

    if args.check:
        print(json.dumps({"command": "python run.py orchestrate", "deployments": deployment_specs()}, indent=2))
        print("This check does not start the scheduler and does not prove runs are being served.")
        return
    from orchestration.flows import serve_ingestions

    print("Starting Prefect schedules in this process. Press Ctrl+C to stop.")
    print(json.dumps(deployment_specs()))
    serve_ingestions()


def cmd_kb_migrate(args):
    """Apply or inspect knowledge-base schema migrations. Does not load JSON."""
    sys.path.insert(0, str(ROOT / "src"))
    from dbconfig import knowledge_database_source, knowledge_database_url, mask_database_url
    from kb_schema.migrate import MigrationError, status, upgrade

    if args.url:
        url = args.url.strip()
        if "YOUR_PASSWORD" in url:
            print("The migration URL still uses YOUR_PASSWORD.")
            sys.exit(1)
    else:
        url = knowledge_database_url()
        if knowledge_database_source() == "DATABASE_URL":
            print(
                "KNOWLEDGE_DATABASE_URL is unset. "
                "DATABASE_URL is used because GENOMIQ_ENV is not production."
            )
        if not url or "YOUR_PASSWORD" in url:
            print("KNOWLEDGE_DATABASE_URL is missing or still uses YOUR_PASSWORD.")
            sys.exit(1)
    print(f"Knowledge database: {mask_database_url(url)}")
    import psycopg

    try:
        with psycopg.connect(url) as conn:
            if args.status:
                report = status(conn)
                print(json.dumps(report, indent=2))
                if report["outdated"]:
                    sys.exit(1)
                return
            applied = upgrade(conn)
    except MigrationError as exc:
        print(str(exc))
        sys.exit(1)
    except Exception as exc:
        print(f"Migration failed ({type(exc).__name__}).")
        sys.exit(1)
    if applied:
        print("Applied: " + ", ".join(applied))
    else:
        print("Already at the current migration.")


def cmd_db_status(args):
    sys.path.insert(0, str(ROOT / "src"))
    from genedb.store import GeneStore

    with GeneStore() as store:
        print(json.dumps(store.counts(), ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(prog="run.py", description="Parsing-Gen CLI")
    sub = parser.add_subparsers(dest="cmd")

    sub.add_parser("build", help="Построить базу знаний из data/")

    p_report = sub.add_parser("report", help="Обработать один файл")
    p_report.add_argument("file", help="Путь к файлу (.txt/.md/.docx/.pdf/.vcf/.hl7)")
    p_report.add_argument(
        "--kb-version",
        help="Immutable knowledge-base version id. Omit to use the live knowledge base.",
    )

    p_sync = sub.add_parser("sync", help="Обновить живую БД генов из OMIM/ClinVar/ClinPGx")
    p_sync.add_argument("--genes", help="Список символов через запятую (по умолчанию все из базы знаний)")
    p_sync.add_argument("--sources", help="omim,clinvar,clinpgx (по умолчанию все)")
    p_sync.add_argument("--no-backup", action="store_true", help="Не делать бэкап перед синхронизацией")

    p_backup = sub.add_parser("backup", help="Снимок SQLite и JSON базы знаний")
    p_backup.add_argument("--list", action="store_true", help="Показать бэкапы")
    p_backup.add_argument("--restore", metavar="ID", help="Восстановить бэкап по timestamp")
    p_backup.add_argument("--what", default="all", choices=["all", "sqlite", "knowledge"])

    p_pg_backup = sub.add_parser(
        "pg-backup",
        help="Custom-format PostgreSQL backup. Requires an explicit database URL.",
    )
    p_pg_backup.add_argument("--url", required=True, help="postgresql:// URL of the database to back up")
    p_pg_backup.add_argument("--output", required=True, help="Path of the custom-format archive to write")

    p_pg_restore = sub.add_parser(
        "pg-restore",
        help="Restore a custom-format archive into an explicit database. Destructive.",
    )
    p_pg_restore.add_argument("--url", required=True, help="postgresql:// URL of the target database")
    p_pg_restore.add_argument("--input", required=True, help="Custom-format archive to restore")
    p_pg_restore.add_argument(
        "--force",
        action="store_true",
        help="Replace existing objects in the target database",
    )

    sub.add_parser("db-status", help="Статистика живой БД генов")

    p_kb_migrate = sub.add_parser(
        "kb-migrate",
        help="Apply forward-only knowledge-base schema migrations. Does not load JSON.",
    )
    p_kb_migrate.add_argument(
        "--url",
        help="postgresql:// knowledge-base URL. Defaults to KNOWLEDGE_DATABASE_URL.",
    )
    p_kb_migrate.add_argument(
        "--status",
        action="store_true",
        help="Print the current version and exit 1 when the database is outdated",
    )

    p_clinvar = sub.add_parser(
        "clinvar-ingest",
        help="Загрузить ClinVar (Pathogenic / Likely pathogenic) в clinvar_staging",
    )
    p_clinvar.add_argument(
        "--source",
        help="Локальный variant_summary.txt.gz. Без флага файл скачивается с NCBI FTP",
    )
    p_clinvar.add_argument("--chunksize", type=int, default=50_000)

    sub.add_parser(
        "cpic-ingest",
        help="Загрузить руководства и рекомендации CPIC в staging-таблицы",
    )
    p_orchestrate = sub.add_parser(
        "orchestrate",
        help="Serve ClinVar (Tue 02:00 UTC) and CPIC (daily 03:00 UTC) in this process",
    )
    p_orchestrate.add_argument(
        "--check",
        action="store_true",
        help="Print the UTC schedules without starting the scheduler",
    )

    args = parser.parse_args()
    if args.cmd == "build":
        cmd_build(args)
    elif args.cmd == "report":
        cmd_report(args)
    elif args.cmd == "sync":
        cmd_sync(args)
    elif args.cmd == "backup":
        cmd_backup(args)
    elif args.cmd == "pg-backup":
        cmd_pg_backup(args)
    elif args.cmd == "pg-restore":
        cmd_pg_restore(args)
    elif args.cmd == "db-status":
        cmd_db_status(args)
    elif args.cmd == "kb-migrate":
        cmd_kb_migrate(args)
    elif args.cmd == "clinvar-ingest":
        cmd_clinvar_ingest(args)
    elif args.cmd == "cpic-ingest":
        cmd_cpic_ingest(args)
    elif args.cmd == "orchestrate":
        cmd_orchestrate(args)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
