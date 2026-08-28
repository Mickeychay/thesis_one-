"""
Schema validator utility.

Validates taxonomy data against JSON Schema definitions.
"""

import json
from pathlib import Path

try:
    import jsonschema
    JSONSCHEMA_AVAILABLE = True
except ImportError:
    JSONSCHEMA_AVAILABLE = False


class SchemaValidator:
    """
    Validate taxonomy data against JSON Schema.

    Requires jsonschema package to be installed.
    """

    def __init__(self, schema_dir=None):
        """
        Initialize validator.

        Args:
            schema_dir: Optional path to schema directory.
                       Defaults to built-in schemas directory.
        """
        if not JSONSCHEMA_AVAILABLE:
            raise ImportError(
                "jsonschema package is required for validation. "
                "Install with: pip install jsonschema"
            )

        if schema_dir:
            self.schema_dir = Path(schema_dir)
        else:
            # Default to sbhf/schemas directory
            self.schema_dir = Path(__file__).parent.parent / 'schemas'

        # Load schemas
        self._schemas = {}

    def validate(self, data, schema_type):
        """
        Validate data against schema.

        Args:
            data: Taxonomy data to validate
            schema_type: Type of schema ('problems', 'actors', 'interactions')

        Returns:
            tuple: (is_valid, errors)
                   is_valid: bool
                   errors: list of error messages
        """
        schema = self._load_schema(schema_type)

        try:
            jsonschema.validate(instance=data, schema=schema)
            return True, []
        except jsonschema.ValidationError as e:
            return False, [str(e)]
        except jsonschema.SchemaError as e:
            return False, [f"Schema error: {str(e)}"]

    def _load_schema(self, schema_type):
        """
        Load JSON Schema definition.

        Args:
            schema_type: Type of schema

        Returns:
            dict: JSON Schema definition
        """
        if schema_type in self._schemas:
            return self._schemas[schema_type]

        schema_file = f"{schema_type}_schema.json"
        schema_path = self.schema_dir / schema_file

        if not schema_path.exists():
            raise FileNotFoundError(f"Schema file not found: {schema_path}")

        with open(schema_path, 'r', encoding='utf-8') as f:
            schema = json.load(f)

        self._schemas[schema_type] = schema
        return schema


def validate_taxonomy_file(filepath, schema_type):
    """
    Convenience function to validate a taxonomy file.

    Args:
        filepath: Path to taxonomy JSON file
        schema_type: Type of schema ('problems', 'actors', 'interactions')

    Returns:
        tuple: (is_valid, errors)
    """
    if not JSONSCHEMA_AVAILABLE:
        return False, ["jsonschema package not installed"]

    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)

    validator = SchemaValidator()
    return validator.validate(data, schema_type)
