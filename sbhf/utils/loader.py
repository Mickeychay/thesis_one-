"""
Taxonomy loader utility.

Handles loading taxonomy data from JSON files.
"""

import json
from pathlib import Path


class TaxonomyLoader:
    """
    Load taxonomy data from JSON files.

    Supports loading from custom directories or default built-in schemas.
    """

    def __init__(self, data_dir=None):
        """
        Initialize loader.

        Args:
            data_dir: Optional path to custom taxonomy directory.
                     Defaults to built-in schemas directory.
        """
        if data_dir:
            self.data_dir = Path(data_dir)
        else:
            # Default to sbhf/schemas directory
            self.data_dir = Path(__file__).parent.parent / 'schemas'

    def load_problems(self):
        """Load problems taxonomy."""
        return self._load_json('problems.json')

    def load_actors(self):
        """Load actors taxonomy."""
        return self._load_json('actors.json')

    def load_interactions(self):
        """Load interactions taxonomy."""
        return self._load_json('interactions.json')

    def _load_json(self, filename):
        """
        Load JSON file.

        Args:
            filename: Name of JSON file to load

        Returns:
            Dictionary containing taxonomy data

        Raises:
            FileNotFoundError: If file does not exist
            json.JSONDecodeError: If file is not valid JSON
        """
        filepath = self.data_dir / filename

        if not filepath.exists():
            raise FileNotFoundError(f"Taxonomy file not found: {filepath}")

        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)

    def validate_structure(self, data, schema_type):
        """
        Validate that loaded data has required structure.

        Args:
            data: Loaded taxonomy data
            schema_type: Type of schema ('problems', 'actors', 'interactions')

        Returns:
            bool: True if valid

        Raises:
            ValueError: If structure is invalid
        """
        required_fields = ['$schema', 'domain', 'version']

        for field in required_fields:
            if field not in data:
                raise ValueError(f"Missing required field: {field}")

        # Check schema type
        expected_schema = f"sbhf-{schema_type.rstrip('s')}-v1.0"
        if data.get('$schema') != expected_schema:
            raise ValueError(
                f"Invalid schema type. Expected {expected_schema}, "
                f"got {data.get('$schema')}"
            )

        # Check domain
        if data.get('domain') != 'social_behavioral_health':
            raise ValueError(
                f"Invalid domain. Expected 'social_behavioral_health', "
                f"got {data.get('domain')}"
            )

        # Check data container
        container_name = schema_type
        if container_name not in data:
            raise ValueError(f"Missing data container: {container_name}")

        return True
