# -*- coding: utf-8 -*-
# src/utils/base_graph_viz.py

THEME = {
    'primary_text': '#2c3e50',
    'secondary_text': '#34495e',
    'annotation_text': '#95a5a6',
    'bg_color': 'white',
    'font_family': 'Arial',
    'colorscale': 'Darkmint'
}


def apply_common_layout(fig, title, subtitle, sample_size, custom_annotation=False):
    """applies common styles for all plots"""
    fig.update_layout(
        title=dict(
            text=f'<b>{title}</b><br><span style="font-size:16px; color:gray">{subtitle}</span>',
            font=dict(family=THEME['font_family'], size=28, color=THEME['primary_text']),
            x=0.5,
            y=0.95
        ),
        paper_bgcolor=THEME['bg_color'],
        plot_bgcolor=THEME['bg_color'],
        width=1000,
        height=500,
        margin=dict(l=20, r=80, t=100, b=80),

        yaxis=dict(
            showgrid=False, showline=False,
            tickfont=dict(family=THEME['font_family'], size=18, color=THEME['secondary_text']),
            ticksuffix='  ', automargin=True
        ),
        xaxis=dict(
            showgrid=False, showline=False, showticklabels=False,
            zeroline=False
        ),
        bargap=0.3
    )

    # annotation
    if not custom_annotation:
        fig.add_annotation(
            text=f"Based on analysis on {sample_size} job positions",
            xref="paper", yref="paper",
            x=0, y=-0.15,
            showarrow=False,
            font=dict(size=12, color=THEME['annotation_text']),
            xanchor='left'
        )

    return fig