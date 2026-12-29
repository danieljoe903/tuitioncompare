"""Preview or enable the BNU published tuition display and save a source backup."""
from pathlib import Path
from tempfile import NamedTemporaryFile

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from app.scraping.uk.bnu.pgt12_public_comparison import patch


class Command(BaseCommand):
    help = "Enable the reviewed tuition display for the 12 BNU courses."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        path = root / "app/views.py"
        temp = None
        try:
            original = path.read_bytes()
            updated = patch(original)
            if updated == original:
                self.stdout.write("BNU published tuition display already enabled.")
                return
            if not options["apply"]:
                self.stdout.write("BNU published tuition display can be enabled for the 12 reviewed records.")
                return
            folder = root / "logs/bnu" / (
                "pgt12-published-tuition-" + timezone.now().strftime("%Y%m%dT%H%M%S%fZ")
            )
            folder.mkdir(parents=True)
            backup = folder / "views.py.before"
            backup.write_bytes(original)
            with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
                temp = Path(stream.name)
                stream.write(updated)
            temp.chmod(path.stat().st_mode)
            if path.read_bytes() != original:
                raise ValueError("app/views.py changed while preparing the BNU comparison update.")
            temp.replace(path)
        except (OSError, ValueError, SyntaxError) as exc:
            raise CommandError(str(exc)) from exc
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)
        self.stdout.write(f"BNU published tuition display enabled. Backup: {backup}")
