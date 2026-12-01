"""Fetch only the daily CSV from the official LifeSnaps v4 ZIP using HTTP ranges.

Abort if range requests are unsupported; never silently download the full archive.
ZIP CRC is checked by zipfile; the receipt records the member hash and source.
"""
import hashlib
import io
import json
from pathlib import Path
import re
import ssl
import urllib.request
import zipfile

URL = "https://zenodo.org/records/7229547/files/rais_anonymized.zip?download=1"


def fetch_range(spec):
    request = urllib.request.Request(URL, headers={"Range": f"bytes={spec}", "Accept-Encoding": "identity"})
    # Python.org macOS installs may lack their own CA bundle. Keep verification
    # enabled and use the system bundle where present, otherwise Python's default.
    bundle = Path("/etc/ssl/cert.pem")
    context = ssl.create_default_context(cafile=str(bundle) if bundle.is_file() else None)
    with urllib.request.urlopen(request, timeout=45, context=context) as response:
        if response.status != 206:
            raise RuntimeError("Server did not honor Range; full download refused")
        match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", response.headers.get("Content-Range", ""))
        if not match:
            raise RuntimeError("Missing range bounds")
        start, end, total = map(int, match.groups())
        if end - start + 1 > 32 * 1024 * 1024:
            raise RuntimeError("Unexpected large range")
        data = response.read(end - start + 2)
        if len(data) != end - start + 1:
            raise RuntimeError("Truncated range response")
        return start, total, data


class RemoteZip(io.RawIOBase):
    def __init__(self):
        super().__init__()
        self.tail_start, self.size, self.tail = fetch_range("-65557")
        self.position = 0

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=0):
        self.position = offset + (0 if whence == 0 else self.position if whence == 1 else self.size)
        if self.position < 0:
            raise ValueError("Negative seek")
        return self.position

    def read(self, size=-1):
        size = min(size if size >= 0 else self.size, self.size - self.position)
        if size <= 0:
            return b""
        if size > 32 * 1024 * 1024:
            raise RuntimeError("Read too large")
        if self.position >= self.tail_start:
            result = self.tail[self.position - self.tail_start:self.position - self.tail_start + size]
        else:
            start, total, result = fetch_range(f"{self.position}-{self.position + size - 1}")
            if start != self.position or total != self.size or len(result) != size:
                raise RuntimeError("Range response does not match requested bytes")
        self.position += len(result)
        return result


if __name__ == "__main__":
    destination = Path(__file__).resolve().parent / "local" / "sources" / "lifesnaps_daily.csv"
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        raise SystemExit("Destination already exists; not replacing it")
    with RemoteZip() as remote, zipfile.ZipFile(remote) as archive:
        candidates = [i for i in archive.infolist() if i.filename.endswith("/daily_fitbit_sema_df_unprocessed.csv")]
        if len(candidates) != 1:
            raise RuntimeError("Expected exactly one daily table")
        member = candidates[0]
        if member.file_size > 64 * 1024 * 1024:
            raise RuntimeError("Daily table exceeds expected bounded size")
        content = archive.read(member)
        destination.write_bytes(content)
        destination.chmod(0o600)
        receipt = {"url": URL, "member": member.filename, "archive_bytes": remote.size,
                   "csv_bytes": len(content), "zip_crc32": f"{member.CRC:08x}",
                   "sha256": hashlib.sha256(content).hexdigest(), "zip_crc_checked": True}
    destination.with_suffix(".receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt, indent=2))
