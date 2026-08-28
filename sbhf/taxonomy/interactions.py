"""
Interactions taxonomy module.

Provides access to social interaction patterns and filtering capabilities.
"""

class Interactions:
    """
    Interaction patterns taxonomy interface.

    Provides methods to access, search, and filter interaction patterns
    for social and behavioral health contexts.
    """

    def __init__(self, data):
        """
        Initialize Interactions taxonomy.

        Args:
            data: Dictionary containing interaction taxonomy data
        """
        self.data = data
        self._interactions = data.get('interactions', {})
        self._cache = {}

    def get(self, key):
        """
        Get interaction by key.

        Args:
            key: Interaction key

        Returns:
            Interaction dict or None if not found
        """
        return self._interactions.get(key)

    def get_by_id(self, interaction_id):
        """
        Get interaction by ID.

        Args:
            interaction_id: Interaction ID (e.g., 'int_physical_harm')

        Returns:
            Interaction dict or None if not found
        """
        if interaction_id in self._cache:
            return self._cache[interaction_id]

        for key, interaction in self._interactions.items():
            if interaction.get('id') == interaction_id:
                self._cache[interaction_id] = interaction
                return interaction
        return None

    def find_by_term(self, term):
        """
        Find interaction by matching term against action or variants.

        Args:
            term: Term to search (e.g., 'ทำร้าย', 'ตี')

        Returns:
            Interaction dict or None if not found
        """
        term_lower = term.lower()

        for key, interaction in self._interactions.items():
            # Check action
            if interaction.get('action', '').lower() == term_lower:
                return interaction

            # Check normalized
            if interaction.get('normalized', '').lower() == term_lower:
                return interaction

            # Check variants
            variants = interaction.get('variants', [])
            if any(v.lower() == term_lower for v in variants):
                return interaction

        return None

    def all(self):
        """Get all interactions."""
        return list(self._interactions.values())

    def filter(self, **kwargs):
        """
        Filter interactions by criteria.

        Args:
            domain: Filter by domain (e.g., 'violence', 'self_harm')
            pattern: Filter by pattern (e.g., 'agent_to_target', 'self_directed')
            severity: Filter by severity level

        Returns:
            List of matching interactions
        """
        results = []

        for key, interaction in self._interactions.items():
            match = True

            # Domain filter
            if 'domain' in kwargs:
                if interaction.get('domain') != kwargs['domain']:
                    match = False

            # Pattern filter
            if 'pattern' in kwargs:
                if interaction.get('pattern') != kwargs['pattern']:
                    match = False

            # Severity filter
            if 'severity' in kwargs:
                if interaction.get('severity') != kwargs['severity']:
                    match = False

            if match:
                results.append(interaction)

        return results

    def search(self, query):
        """
        Search interactions by action name or variants.

        Args:
            query: Search term

        Returns:
            List of matching interactions
        """
        results = []
        query_lower = query.lower()

        for key, interaction in self._interactions.items():
            # Search in action
            if query_lower in interaction.get('action', '').lower():
                results.append(interaction)
                continue

            # Search in action_en
            if query_lower in interaction.get('action_en', '').lower():
                results.append(interaction)
                continue

            # Search in variants
            variants = interaction.get('variants', [])
            if any(query_lower in v.lower() for v in variants):
                results.append(interaction)

        return results

    def domains(self):
        """Get list of all domains."""
        domains = set()
        for interaction in self._interactions.values():
            domains.add(interaction.get('domain'))
        return sorted(list(domains))

    def patterns(self):
        """Get list of all patterns."""
        patterns = set()
        for interaction in self._interactions.values():
            patterns.add(interaction.get('pattern'))
        return sorted(list(patterns))

    def __len__(self):
        return len(self._interactions)

    def __iter__(self):
        return iter(self._interactions.items())

    def __repr__(self):
        return f"<Interactions count={len(self._interactions)}>"
