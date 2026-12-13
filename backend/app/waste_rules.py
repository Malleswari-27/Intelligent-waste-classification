"""Domain rules for recyclability status and disposal guidance across TrashNet classes."""

from dataclasses import dataclass


@dataclass(frozen=True)
class WasteGuidance:
    category: str
    display_name: str
    recyclable: bool
    recyclable_status: str
    bin_type: str
    bin_color: str
    recommendations: list[str]
    avoid: str
    environmental_note: str


WASTE_RULES: dict[str, WasteGuidance] = {
    "cardboard": WasteGuidance(
        category="cardboard",
        display_name="Cardboard",
        recyclable=True,
        recyclable_status="Recyclable",
        bin_type="Paper & Cardboard Recycling Bin",
        bin_color="#2563eb",
        recommendations=[
            "Flatten boxes completely to save bin and collection truck space.",
            "Remove packing tape, shipping labels, and foam inserts if possible.",
            "Keep cardboard dry and clean before placing it in the recycling bin.",
        ],
        avoid="Do not recycle oil-soaked or food-stained sections (e.g., greasy pizza box bottoms).",
        environmental_note="Recycling 1 ton of cardboard saves ~9 cubic yards of landfill space.",
    ),
    "glass": WasteGuidance(
        category="glass",
        display_name="Glass",
        recyclable=True,
        recyclable_status="Recyclable",
        bin_type="Glass Recycling Bin",
        bin_color="#059669",
        recommendations=[
            "Empty and rinse bottles or jars to remove food and liquid residue.",
            "Remove metal or plastic caps and sort them separately if required locally.",
            "Separate by color if your municipal recycling center requires it.",
        ],
        avoid="Do not mix in ceramics, mirrors, light bulbs, or Pyrex cookware.",
        environmental_note="Glass can be recycled endlessly without loss of purity or quality.",
    ),
    "metal": WasteGuidance(
        category="metal",
        display_name="Metal",
        recyclable=True,
        recyclable_status="Recyclable",
        bin_type="Metal & Cans Recycling Bin",
        bin_color="#0284c7",
        recommendations=[
            "Rinse aluminum and steel cans before recycling.",
            "Leave labels on—recycling smelters burn them off safely.",
            "Place sharp tin lids inside the can and pinch the top closed for safety.",
        ],
        avoid="Do not include pressurized aerosol cans with leftover contents or batteries.",
        environmental_note="Recycling aluminum saves up to 95% of the energy needed to make new aluminum.",
    ),
    "paper": WasteGuidance(
        category="paper",
        display_name="Paper",
        recyclable=True,
        recyclable_status="Recyclable",
        bin_type="Paper Recycling Bin",
        bin_color="#2563eb",
        recommendations=[
            "Keep paper clean, dry, and unshredded where possible.",
            "Bundle newspapers, office paper, and magazines together.",
            "Remove plastic windows from envelopes when practical.",
        ],
        avoid="Do not recycle tissues, paper towels, waxed paper, or thermal receipts.",
        environmental_note="Recycling paper reduces deforestation and saves ~7,000 gallons of water per ton.",
    ),
    "plastic": WasteGuidance(
        category="plastic",
        display_name="Plastic",
        recyclable=True,
        recyclable_status="Recyclable",
        bin_type="Plastic Recycling Bin",
        bin_color="#0d9488",
        recommendations=[
            "Empty, rinse, and dry plastic bottles and containers.",
            "Check the resin identification code (#1 PET and #2 HDPE are widely accepted).",
            "Replace caps on empty plastic bottles if advised by local guidelines.",
        ],
        avoid="Do not place plastic bags or film wraps into curbside bins—they jam sorting machines.",
        environmental_note="Proper plastic sorting prevents microplastic pollution in waterways and oceans.",
    ),
    "trash": WasteGuidance(
        category="trash",
        display_name="General Trash",
        recyclable=False,
        recyclable_status="Non-Recyclable",
        bin_type="General Waste / Landfill Bin",
        bin_color="#dc2626",
        recommendations=[
            "Dispose in the general waste / non-recyclable bin.",
            "Keep out of recycling streams to avoid contaminating recyclable batches.",
            "Check if hazardous components (batteries, e-waste) need a special drop-off.",
        ],
        avoid="Never place contaminated or composite non-recyclables in recycling bins.",
        environmental_note="Keeping non-recyclables out of recycling bins prevents entire batches from being landfilled.",
    ),
}

ALL_CATEGORIES = list(WASTE_RULES.keys())


def get_waste_guidance(category: str) -> WasteGuidance:
    """Return disposal guidance for a predicted category, defaulting safely to trash."""
    return WASTE_RULES.get(category.lower(), WASTE_RULES["trash"])
