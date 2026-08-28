"""
Actors taxonomy module.

Provides access to social actor roles and filtering capabilities.
"""

class Actors:
    """
    Actor roles taxonomy interface.

    Provides methods to access, search, and filter actor roles
    for social and behavioral health contexts.
    """

    def __init__(self, data):
        """
        Initialize Actors taxonomy.

        Args:
            data: Dictionary containing actor taxonomy data
        """
        self.data = data
        self._actors = data.get('actors', {})
        self._cache = {}

    def get(self, key):
        """
        Get actor by key.

        Args:
            key: Actor key (e.g., 'parent', 'child')

        Returns:
            Actor dict or None if not found
        """
        return self._actors.get(key)

    def get_by_id(self, actor_id):
        """
        Get actor by ID.

        Args:
            actor_id: Actor ID (e.g., 'actor_parent')

        Returns:
            Actor dict or None if not found
        """
        if actor_id in self._cache:
            return self._cache[actor_id]

        for key, actor in self._actors.items():
            if actor.get('id') == actor_id:
                self._cache[actor_id] = actor
                return actor
        return None

    def find_by_term(self, term):
        """
        Find actor by matching term against variants.

        Args:
            term: Term to search (e.g., 'พ่อ', 'แม่')

        Returns:
            Actor dict or None if not found
        """
        term_lower = term.lower()

        for key, actor in self._actors.items():
            # Check name
            if actor.get('name', '').lower() == term_lower:
                return actor

            # Check variants
            variants = actor.get('variants', [])
            if any(v.lower() == term_lower for v in variants):
                return actor

        return None

    def all(self):
        """Get all actors."""
        return list(self._actors.values())

    def filter(self, **kwargs):
        """
        Filter actors by criteria.

        Args:
            relationship_group: Filter by group (e.g., 'family', 'peer')
            role__contains: Filter actors whose typical_roles contain value
            power_dynamic: Filter by power dynamic level
            vulnerability: Filter by vulnerability level

        Returns:
            List of matching actors
        """
        results = []

        for key, actor in self._actors.items():
            match = True

            # Relationship group filter
            if 'relationship_group' in kwargs:
                if actor.get('relationship_group') != kwargs['relationship_group']:
                    match = False

            # Role contains filter
            if 'role__contains' in kwargs:
                roles = actor.get('typical_roles', [])
                if kwargs['role__contains'] not in roles:
                    match = False

            # Context filters
            context = actor.get('context', {})

            if 'power_dynamic' in kwargs:
                if context.get('power_dynamic') != kwargs['power_dynamic']:
                    match = False

            if 'vulnerability' in kwargs:
                if context.get('vulnerability') != kwargs['vulnerability']:
                    match = False

            if match:
                results.append(actor)

        return results

    def search(self, query):
        """
        Search actors by name or variants.

        Args:
            query: Search term

        Returns:
            List of matching actors
        """
        results = []
        query_lower = query.lower()

        for key, actor in self._actors.items():
            # Search in name
            if query_lower in actor.get('name', '').lower():
                results.append(actor)
                continue

            # Search in name_en
            if query_lower in actor.get('name_en', '').lower():
                results.append(actor)
                continue

            # Search in variants
            variants = actor.get('variants', [])
            if any(query_lower in v.lower() for v in variants):
                results.append(actor)

        return results

    def groups(self):
        """Get list of all relationship groups."""
        groups = set()
        for actor in self._actors.values():
            groups.add(actor.get('relationship_group'))
        return sorted(list(groups))

    def __len__(self):
        return len(self._actors)

    def __iter__(self):
        return iter(self._actors.items())

    def __repr__(self):
        return f"<Actors count={len(self._actors)}>"
