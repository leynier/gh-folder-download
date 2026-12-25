"""
Integration tests for gh-folder-download.

These tests perform REAL downloads from GitHub and save files locally.
Run with: make integration

NOTE: These tests require internet connection and may be slow.
"""

import os

import pytest

from gh_folder_download.config import FilterConfig
from gh_folder_download.filters import FileFilter
from gh_folder_download.rate_limiter import RateLimitedGitHubClient


@pytest.fixture(scope="module")
def github_client():
    """Create a rate-limited GitHub client."""
    token = os.environ.get("GITHUB_TOKEN")
    client = RateLimitedGitHubClient(token=token)
    core_status = client.get_rate_limit_status().get("core", {})
    if not token and core_status.get("remaining", 0) <= 5:
        pytest.skip("Anonymous GitHub API quota is nearly exhausted")
    return client


# Mark all tests in this module as integration tests
pytestmark = pytest.mark.integration


class TestFolderContents:
    """Integration tests for getting folder contents from GitHub."""

    def test_get_root_contents(self, github_client):
        """Test getting contents of repository root."""
        repo = github_client.get_repo("leynier/gh-folder-download")

        contents = repo.get_contents("")

        # Should have some files
        assert len(contents) > 0

        # Should contain common files
        file_names = [c.name for c in contents]
        assert "pyproject.toml" in file_names or "README.md" in file_names or "readme.md" in file_names


class TestRealDownloads:
    """Integration tests that perform actual file downloads."""

    def test_download_folder_with_filter(self, github_client, tmp_path):
        """Test downloading a folder with extension filter."""
        output_dir = tmp_path / "filtered_folder_test"
        output_dir.mkdir()

        repo = github_client.get_repo("leynier/gh-folder-download")

        # Create filter for Python files only
        filter_config = FilterConfig(include_extensions=[".py"])
        file_filter = FileFilter(filter_config)

        # Get folder contents
        contents = repo.get_contents("gh_folder_download")

        # Download only Python files
        downloaded_files = []
        for content in contents:
            if content.type == "file" and file_filter.should_include_file(content.path):
                file_path = output_dir / content.name
                file_path.write_bytes(content.decoded_content)
                downloaded_files.append(file_path)

        # Verify
        assert len(downloaded_files) > 0

        # All files should be .py files
        for file_path in downloaded_files:
            assert file_path.suffix == ".py"


class TestRateLimiting:
    """Integration tests for rate limiting behavior."""

    def test_rate_limit_status(self, github_client):
        """Test getting rate limit status."""
        status = github_client.get_rate_limit_status()

        # Status may be empty if rate limit API changed, just verify it's a dict
        assert isinstance(status, dict)
