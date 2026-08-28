"""
Problems taxonomy module.

Provides access to problem codes and filtering capabilities.
"""

class Problems:
    """
    Problem taxonomy interface.

    Provides methods to access, search, and filter problem codes
    for social and behavioral health contexts.
    """

    def __init__(self, data):
        """
        Initialize Problems taxonomy.

        Args:
            data: Dictionary containing problem taxonomy data
        """
        self.data = data
        self._problems = data.get('problems', {})
        self._cache = {}

    def get(self, key):
        """
        Get problem by key.

        Args:
            key: Problem key (e.g., 'domestic_violence', 'problem_0102')

        Returns:
            Problem dict or None if not found
        """
        return self._problems.get(key)

    def get_by_id(self, problem_id):
        """
        Get problem by ID code.

        Args:
            problem_id: Problem ID (e.g., '0102', 'F32.0')

        Returns:
            Problem dict or None if not found
        """
        if problem_id in self._cache:
            return self._cache[problem_id]

        for key, problem in self._problems.items():
            if problem.get('id') == problem_id:
                self._cache[problem_id] = problem
                return problem
        return None

    def all(self):
        """Get all problems."""
        return list(self._problems.values())

    def filter(self, **kwargs):
        """
        Filter problems by criteria.

        Args:
            category: Filter by category (e.g., 'family', 'mental_health')
            severity__gte: Filter by minimum severity level
            severity__lte: Filter by maximum severity level
            severity__eq: Filter by exact severity level

        Returns:
            List of matching problems
        """
        results = []

        for key, problem in self._problems.items():
            match = True

            # Category filter
            if 'category' in kwargs:
                if problem.get('category') != kwargs['category']:
                    match = False

            # Severity filters
            if 'severity__gte' in kwargs:
                if problem.get('severity', {}).get('level', 0) < kwargs['severity__gte']:
                    match = False

            if 'severity__lte' in kwargs:
                if problem.get('severity', {}).get('level', 0) > kwargs['severity__lte']:
                    match = False

            if 'severity__eq' in kwargs:
                if problem.get('severity', {}).get('level', 0) != kwargs['severity__eq']:
                    match = False

            # Subcategory filter
            if 'subcategory' in kwargs:
                if problem.get('subcategory') != kwargs['subcategory']:
                    match = False

            if match:
                results.append(problem)

        return results

    def search(self, query):
        """
        Search problems by name or indicators.

        Args:
            query: Search term

        Returns:
            List of matching problems
        """
        results = []
        query_lower = query.lower()

        for key, problem in self._problems.items():
            # Search in name
            if query_lower in problem.get('name', '').lower():
                results.append(problem)
                continue

            # Search in name_en
            if query_lower in problem.get('name_en', '').lower():
                results.append(problem)
                continue

            # Search in indicators
            indicators = problem.get('indicators', [])
            if any(query_lower in indicator.lower() for indicator in indicators):
                results.append(problem)

        return results

    def categories(self):
        """Get list of all categories."""
        cats = set()
        for problem in self._problems.values():
            cats.add(problem.get('category'))
        return sorted(list(cats))

    def __len__(self):
        return len(self._problems)

    def __iter__(self):
        return iter(self._problems.items())

    def __repr__(self):
        return f"<Problems count={len(self._problems)}>"
