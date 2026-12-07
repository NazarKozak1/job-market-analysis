# -*- coding: utf-8 -*-
# src/utils/market.py
import plotly.graph_objects as go
from src.visualization.base_graph_viz import THEME, apply_common_layout


def plot_seniority_distribution(df):
    """Generates a horizontal bar chart illustrating the percentage distribution of job vacancies by seniority level."""
    df_filtered = df[df['seniority'] != 'Unknown']
    total_vacancies = len(df_filtered)
    counts_series = df_filtered['seniority'].value_counts()

    sorted_data = counts_series.sort_values(ascending=True)

    labels = sorted_data.index.tolist()
    counts = sorted_data.values.tolist()
    percentages = [(x / total_vacancies * 100) for x in counts]

    fig = go.Figure(go.Bar(
        x=percentages,
        y=labels,
        orientation='h',
        text=percentages,
        textposition='outside',
        texttemplate='<b>%{x:.1f}%</b>',
        hoverinfo='none',
        marker=dict(
            color=percentages,
            colorscale=THEME['colorscale'],
            showscale=False,
            cmin=0,
            cmax=max(percentages) if percentages else 1
        )
    ))

    fig = apply_common_layout(
        fig,
        title='Seniority Level Distribution in Tech Market',
        sample_size=total_vacancies,
        subtitle='',
        custom_annotation=True
    )

    fig.add_annotation(
        text=f"Based on analysis on {total_vacancies} job positions",
        xref="paper", yref="paper",
        x=0, y=-0.1,
        showarrow=False,
        font=dict(size=12, color=THEME['annotation_text']),
        xanchor='left'
    )

    fig.update_layout(
        title=dict(
            text='<b>The market is heavily skewed towards experienced professionals</b><br><span style="font-size:16px; color:gray">Distribution of classified job postings by seniority level (Data for EU 30 Jan.)</span>',
            font=dict(family="Arial", size=28, color='#2c3e50'),
            x=0.5, y=0.95
        )
    )

    if percentages:
        fig.update_xaxes(range=[0, max(percentages) * 1.2])

    return fig


def plot_experience_ladder(df):
    """Generates a bar chart with a trend line showing the median minimum years of experience required for each seniority level."""
    df_clean = df[df['seniority'] != 'Unknown']
    median_exp = df_clean.groupby('seniority')['min_years'].median().sort_values()

    order = ['Intern', 'Junior', 'Middle', 'Senior', 'Lead', 'Principal']
    final_order = [x for x in order if x in median_exp.index]
    values = [median_exp[x] for x in final_order]

    text_labels = [str(int(x)) if x % 1 == 0 else str(x) for x in values]

    fig = go.Figure()

    fig.add_trace(go.Bar(
        x=final_order,
        y=values,
        text=text_labels,
        showlegend=False,
        textposition='inside',
        insidetextanchor='middle',
        textfont=dict(
            family="Arial",
            size=20,
            color='white'
        ),
        marker=dict(
            color=values,
            colorscale=THEME['colorscale'],
            showscale=False
        )
    ))

    fig.add_trace(go.Scatter(
        x=final_order,
        y=values,
        mode='lines+markers',
        line=dict(color='#e74c3c', width=3, dash='dot'),
        name='Career Path'
    ))

    fig = apply_common_layout(
        fig,
        title='<b>Rapid career progression defines the 3-to-5 year experience window</b>',
        subtitle='Median minimum years of experience required by seniority level (Data for EU 30 Jan)',
        sample_size=len(df_clean)
    )

    fig.update_xaxes(
        showticklabels=True,
        tickfont=dict(size=16, family="Arial", color=THEME['primary_text'])
    )

    fig.update_yaxes(title_text="Years (Median)")

    return fig