"""
SBHF: Social & Behavioral Health Framework

A domain-specific taxonomy and detection framework for social science
and behavioral health domains including social work, psychology,
counseling, and mental health services.

Usage:
    from sbhf import SBHF

    framework = SBHF()
    problems = framework.problems.all()
    actors = framework.actors.all()
    interactions = framework.interactions.all()
"""

__version__ = "1.0.0"
__author__ = "Social Work Research Team"

from .taxonomy.problems import Problems
from .taxonomy.actors import Actors
from .taxonomy.interactions import Interactions
from .utils.loader import TaxonomyLoader

class SBHF:
    """
    Main SBHF framework interface.

    Provides unified access to problem taxonomy, actor roles,
    and interaction patterns for social and behavioral health contexts.

    Example:
        >>> framework = SBHF()
        >>> framework.problems.get('domestic_violence')
        >>> framework.actors.filter(group='family')
        >>> framework.interactions.filter(severity='critical')
    """

    def __init__(self, data_dir=None):
        """
        Initialize SBHF framework.

        Args:
            data_dir: Optional path to custom taxonomy data directory.
                     Defaults to built-in schemas.
        """
        loader = TaxonomyLoader(data_dir)

        self.problems = Problems(loader.load_problems())
        self.actors = Actors(loader.load_actors())
        self.interactions = Interactions(loader.load_interactions())

        self.version = __version__
        self.domain = "social_behavioral_health"

    def validate(self):
        """Validate all taxonomies against their schemas."""
        from .validators.schema_validator import SchemaValidator

        validator = SchemaValidator()
        results = {
            'problems': validator.validate(self.problems.data, 'problems'),
            'actors': validator.validate(self.actors.data, 'actors'),
            'interactions': validator.validate(self.interactions.data, 'interactions')
        }
        return results

    def __repr__(self):
        return (f"<SBHF v{self.version} "
                f"problems={len(self.problems)} "
                f"actors={len(self.actors)} "
                f"interactions={len(self.interactions)}>")


__all__ = ['SBHF', 'Problems', 'Actors', 'Interactions']
