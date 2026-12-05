"""Street and area lighting calculator (preliminary design).

Open-source helpers for lighting class lookup (EN 13201 / CIE 115 style),
average illuminance by the lumen method, pole spacing, layout checks,
high-mast area counts, mounting-height suggestions, and links to the
matching SOLARTODO product category pages.

Results are for education and preliminary design. They do not replace a
point-by-point calculation against the official standards.
"""

from .classes import (
    DEFAULT_Q0,
    LIGHTING_CLASSES,
    STANDARD_NOTE,
    ClassSuggestion,
    LightingClassCriteria,
    get_lighting_class,
    list_classes,
    luminance_to_approx_illuminance,
    suggest_lighting_class,
)
from .high_mast import (
    AreaLightingResult,
    MastGridSuggestion,
    luminaires_for_area,
    suggest_mast_grid,
)
from .layout import (
    LayoutCheck,
    check_layout,
    luminaires_per_span_for,
    recommended_spacing,
    spacing_capped_by_ratio,
)
from .lumen import (
    IlluminanceResult,
    SpacingResult,
    average_illuminance,
    max_pole_spacing,
    required_luminous_flux,
)
from .products import (
    PRODUCT_CATEGORIES,
    ProductCategoryMatch,
    suggest_product_categories,
)
from .models import (
    PRELIMINARY_LABEL,
    list_models,
    load_model_library,
    suggest_models,
)
from .mounting import (
    MountingSuggestion,
    suggest_arrangement,
    suggest_mounting_height,
)

from .export import export_text, to_csv, to_json
from .units import add_imperial, from_metric, to_metric, unit_label

__version__ = "1.3.0"
__all__ = [
    "DEFAULT_Q0",
    "LIGHTING_CLASSES",
    "STANDARD_NOTE",
    "AreaLightingResult",
    "ClassSuggestion",
    "IlluminanceResult",
    "LayoutCheck",
    "LightingClassCriteria",
    "MastGridSuggestion",
    "MountingSuggestion",
    "PRELIMINARY_LABEL",
    "PRODUCT_CATEGORIES",
    "ProductCategoryMatch",
    "SpacingResult",
    "add_imperial",
    "average_illuminance",
    "check_layout",
    "from_metric",
    "get_lighting_class",
    "list_models",
    "list_classes",
    "load_model_library",
    "luminance_to_approx_illuminance",
    "luminaires_for_area",
    "luminaires_per_span_for",
    "max_pole_spacing",
    "recommended_spacing",
    "required_luminous_flux",
    "spacing_capped_by_ratio",
    "suggest_arrangement",
    "suggest_lighting_class",
    "suggest_mast_grid",
    "suggest_models",
    "suggest_mounting_height",
    "suggest_product_categories",
    "to_metric",
    "unit_label",
    "__version__",
    "export_text",
    "to_csv",
    "to_json",
]
