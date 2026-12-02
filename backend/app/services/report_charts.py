"""Matplotlib chart rendering for the PDF report."""

from io import BytesIO

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from app.services.report_labels import PALETTE


def render_category_chart(categories: list[tuple[str, float]]) -> bytes:
    """Render category coverage as a readable 0–100 % horizontal bar chart."""
    if not categories:
        return b""
    height = max(2.2, min(5.5, 1.0 + len(categories) * 0.48))
    fig = Figure(figsize=(7.1, height), dpi=200)
    FigureCanvasAgg(fig)
    axis = fig.add_subplot(111)
    labels = [category for category, _ in categories]
    values = [coverage * 100 for _, coverage in categories]
    positions = list(range(len(categories)))
    bars = axis.barh(positions, values, height=0.55, color=PALETTE["primary"])
    axis.set_yticks(positions, labels)
    axis.invert_yaxis()
    axis.set_xlim(0, 100)
    axis.set_xlabel("Couverture (%)")
    axis.grid(axis="x", linestyle=":", linewidth=0.7, alpha=0.5)
    axis.spines["top"].set_visible(False)
    axis.spines["right"].set_visible(False)
    axis.tick_params(axis="y", labelsize=8)
    for bar, value in zip(bars, values, strict=True):
        axis.text(
            min(value + 2, 98),
            bar.get_y() + bar.get_height() / 2,
            f"{value:.1f}".replace(".", ",") + " %",
            va="center",
            fontsize=8,
        )
    fig.tight_layout(pad=0.8)
    output = BytesIO()
    fig.savefig(output, format="png", dpi=200, bbox_inches="tight")
    fig.clear()
    return output.getvalue()
