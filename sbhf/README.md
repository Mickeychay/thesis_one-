# SBHF: Social & Behavioral Health Framework

A domain-specific taxonomy and detection framework for social science and behavioral health domains including social work, psychology, counseling, and mental health services.

## Features

- ✅ **Standardized Taxonomy**: Well-defined schemas for problems, actors, and interactions
- ✅ **Domain-Specific**: Optimized for social and behavioral health contexts
- ✅ **Bilingual Support**: Thai and English naming
- ✅ **Easy to Use**: Clean API with filtering and search capabilities
- ✅ **Extensible**: JSON-based schemas that can be customized
- ✅ **Validated**: JSON Schema validation support

## Installation

```bash
# From source
cd thesis_one-
pip install -e .

# Optional: Install validation support
pip install jsonschema
```

## Quick Start

```python
from sbhf import SBHF

# Initialize framework
framework = SBHF()

# Access problems
problem = framework.problems.get_by_id('0102')
print(problem['name'])  # "การใช้ความรุนแรงระหว่างคู่สมรส"
print(problem['severity'])  # {'level': 4, 'label': 'critical'}

# Filter problems
family_problems = framework.problems.filter(category='family')
critical_problems = framework.problems.filter(severity__gte=4)

# Search
results = framework.problems.search('ความรุนแรง')

# Access actors
parent = framework.actors.get('บดา')
print(parent['name_en'])  # "Father"

# Find actor by Thai term
actor = framework.actors.find_by_term('พ่อ')

# Filter actors
family_actors = framework.actors.filter(relationship_group='family')
vulnerable = framework.actors.filter(vulnerability='high')

# Access interactions
harm = framework.interactions.find_by_term('ทำร้าย')
print(harm['severity'])  # "high"

# Filter interactions
violence = framework.interactions.filter(domain='violence')
self_harm = framework.interactions.filter(pattern='self_directed')
```

## Taxonomy Structure

### Problems
- **202 problem codes** covering family, mental health, abuse, substance use, etc.
- Severity levels: 1 (mild) to 5 (emergency)
- Rich indicators (keywords)
- Contextual requirements

### Actors
- **31 social actor roles** (parent, child, teacher, peer, etc.)
- Relationship groups (family, peer, professional, etc.)
- Power dynamics and vulnerability attributes
- Variant terms support

### Interactions
- **33 interaction patterns** (violence, abuse, neglect, self-harm, etc.)
- Pattern types (self_directed, agent_to_target, mutual)
- Severity levels (critical, high, moderate, low)
- Contextual requirements

## Schema Format

All taxonomies follow SBHF v1.0 schema standard:

```json
{
  "$schema": "sbhf-problem-v1.0",
  "domain": "social_behavioral_health",
  "version": "1.0.0",
  "metadata": {...},
  "problems": {...}
}
```

## API Reference

### SBHF

Main framework class:

```python
framework = SBHF(data_dir=None)
framework.problems  # Problems taxonomy
framework.actors    # Actors taxonomy
framework.interactions  # Interactions taxonomy
framework.validate()  # Validate all taxonomies
```

### Problems

```python
problems.get(key)  # Get by key
problems.get_by_id(id)  # Get by problem ID
problems.all()  # Get all problems
problems.filter(**kwargs)  # Filter problems
problems.search(query)  # Search problems
problems.categories()  # List categories
```

### Actors

```python
actors.get(key)  # Get by key
actors.get_by_id(id)  # Get by actor ID
actors.find_by_term(term)  # Find by Thai/English term
actors.all()  # Get all actors
actors.filter(**kwargs)  # Filter actors
actors.search(query)  # Search actors
actors.groups()  # List relationship groups
```

### Interactions

```python
interactions.get(key)  # Get by key
interactions.get_by_id(id)  # Get by interaction ID
interactions.find_by_term(term)  # Find by action term
interactions.all()  # Get all interactions
interactions.filter(**kwargs)  # Filter interactions
interactions.search(query)  # Search interactions
interactions.domains()  # List domains
interactions.patterns()  # List patterns
```

## Domain Scope

SBHF is designed specifically for **social science and behavioral health domains**:

✅ Social work and human services  
✅ Behavioral health and mental health  
✅ Psychology and counseling  
✅ Child protection and family services  

❌ Out of scope: Medical diagnosis, legal documents, technical domains

## Validation

```python
# Validate taxonomy data
is_valid, errors = framework.validate()

# Validate specific file
from sbhf.validators import validate_taxonomy_file
is_valid, errors = validate_taxonomy_file('custom.json', 'problems')
```

## Customization

### Custom Taxonomy Directory

```python
framework = SBHF(data_dir='/path/to/custom/taxonomies')
```

### Custom Taxonomy Structure

Place your custom JSON files following SBHF schema:

```
custom_taxonomies/
├── problems.json
├── actors.json
└── interactions.json
```

Each file must follow the SBHF schema format with required fields.

## Schema Standards

SBHF follows these design principles:

1. **Human-Readable Keys**: Use descriptive names, not codes
2. **Bilingual Support**: Thai (primary) + English
3. **Flat Structure**: Minimal nesting for simplicity
4. **Domain Vocabulary**: Use terminology from target disciplines
5. **Extensible**: Easy to add new entries

## Contributing

To extend the taxonomy:

1. Add entries to appropriate JSON file in `sbhf/schemas/`
2. Follow the schema format
3. Validate with JSON Schema
4. Test with framework API

## License

MIT License - See LICENSE file for details

## Citation

```bibtex
@software{sbhf2024,
  title = {SBHF: Social and Behavioral Health Framework},
  author = {Social Work Research Team},
  year = {2024},
  version = {1.0.0}
}
```

## Version History

- **1.0.0** (2024-01): Initial release
  - 202 problem codes
  - 31 actor roles
  - 33 interaction patterns
  - JSON Schema validation
  - Full API support
