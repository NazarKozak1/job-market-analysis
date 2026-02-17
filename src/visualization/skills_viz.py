# -*- coding: utf-8 -*-
# src/utils/skills_viz.py
import plotly.graph_objects as go
import pandas as pd
from src.visualization.base_graph_viz import THEME
from plotly.subplots import make_subplots



def plot_top_skills_distribution(df, total_vacancies):
    """Generates a horizontal bar chart displaying the top 10 most required technical skills and their market share."""
    skills_dict = df["normalized_skills"].value_counts().to_dict()

    skills = list(skills_dict.keys())[:10][::-1]
    counts = list(skills_dict.values())[:10][::-1]
    percentages = [(x / total_vacancies * 100) for x in counts]

    skill_name_map = {
        'Sql': 'SQL',
        'Aws': 'AWS',
        'Gcp': 'GCP',
        'Pytorch': 'PyTorch',
        'Tensorflow': 'TensorFlow',
    }

    skills = [skill_name_map.get(skill, skill) for skill in skills]

    fig = go.Figure(go.Bar(
        x=percentages,
        y=skills,
        orientation='h',
        text=percentages,
        textposition='outside',
        texttemplate='<b>%{x:.1f}%</b>',
        hoverinfo='none',

        marker=dict(
            color=percentages,
            colorscale='Teal',
            showscale=False,
            cmin=0,
            cmax=max(percentages)
        )
    ))

    fig.update_layout(
        title=dict(
            text='<b>Python and SQL remain the undisputed foundation of Data Science</b><br><span style="font-size:16px; color:gray">Percentage of job postings requiring specific technical skills (Data for EU, 30 Jan)</span>',
            font=dict(family="Arial", size=28, color='#2c3e50'),
            x=0.5,
            y=0.95
        ),

        paper_bgcolor='white',
        plot_bgcolor='white',
        width=1200,
        height=680,
        margin=dict(l=20, r=80, t=100, b=60),

        yaxis=dict(
            showgrid=False,
            showline=False,
            tickfont=dict(family="Arial", size=18, color='#34495e'),
            ticksuffix='  ',
            automargin=True
        ),

        xaxis=dict(
            showgrid=False,
            showline=False,
            showticklabels=False,
            zeroline=False,
            range=[0, max(percentages) * 1.15]
        ),

        bargap=0.25
    )

    fig.add_annotation(
        text=f"Based on analysis of {total_vacancies} job descriptions",
        xref="paper", yref="paper",
        x=0, y=-0.05,
        showarrow=False,
        font=dict(size=12, color="#95a5a6"),
        xanchor='left'
    )

    return fig


def plot_cloud_provider_distribution(df):
    """Generates a donut chart visualizing the market share distribution between major cloud providers (AWS, Azure, and GCP)."""
    skills_counts = df["normalized_skills"].value_counts().to_dict()

    aws_count = skills_counts.get('Aws', 0)
    azure_count = skills_counts.get('Azure', 0)
    gcp_count = skills_counts.get('Gcp', 0)

    labels = ['AWS', 'Azure', 'GCP']
    values = [aws_count, azure_count, gcp_count]
    colors = ['#FF9900', '#0089D6', '#4285F4']

    if sum(values) == 0:
        print("Warning: No cloud providers found in 'normalized_skills'. Check key names (e.g., 'Aws' vs 'AWS').")

    total_vacancies = sum(values)

    fig = go.Figure(data=[go.Pie(
        labels=labels,
        values=values,
        hole=.5,
        textinfo='label+percent',
        textposition='inside',
        insidetextorientation='horizontal',
        textfont=dict(size=19, color='white'),
        marker=dict(colors=colors, line=dict(color='#ffffff', width=2))
    )])

    fig.update_layout(
        title=dict(
            text='<b>AWS and GCP go head-to-head in the Data Science market</b><br><span style="font-size:16px; color:gray">Distribution of cloud provider requirements in job postings (Data for EU, 30 Jan)</span>',
            font=dict(family="Arial", size=24, color='#2c3e50'),
            x=0.5,
            xanchor='center'
        ),
        showlegend=False,
        width=800,
        height=600,
        template='plotly_white',
        margin=dict(b=100)
    )

    fig.add_annotation(
        text=f"Based on analysis of {total_vacancies} job descriptions",
        xref="paper", yref="paper",
        x=0.5,
        y=-0.1,
        xanchor='center',
        showarrow=False,
        font=dict(size=12, color="gray")
    )

    return fig



def plot_aws_ecosystem_distribution(data_clean, min_threshold=5.0):
    """Generates a horizontal bar chart showing the adoption rate of specific AWS services within the data ecosystem."""
    skills_data = data_clean["normalized_skills"].value_counts().to_dict()
    aws_total_count = skills_data.get('Aws', 0)

    if aws_total_count == 0:
        aws_total_count = 1

    aws_mapping = {
        'Redshift': ['Redshift', 'Aws (S3, Redshift, Athena, Glue, Lambda)'],
        'S3': ['S3', 'Amazon S3', 'Aws (S3, Redshift, Athena, Glue, Lambda)', 'S3/Cloud Storage'],
        'Glue': ['Glue', 'Aws Glue', 'Aws (S3, Redshift, Athena, Glue, Lambda)'],
        'Athena': ['Athena', 'Aws Athena', 'Aws (S3, Redshift, Athena, Glue, Lambda)'],
        'EMR': ['Emr', 'Aws Emr'],
        'Kinesis': ['Kinesis', 'Aws Kinesis', 'Kinesis/Firehose'],
        'Lake Formation': ['Aws Lake Formation'],
        'MWAA': ['Aws Mwaa'],
        'Lambda': ['Lambda', 'Aws (S3, Redshift, Athena, Glue, Lambda)', 'Aws Lambda Powertools'],
        'EC2': ['Ec2'],
        'ECS/EKS (Containers)': ['Ecs', 'Aws Ecs Fargate', 'Amazon Eks', 'Ecs Fargate'],
        'Batch/Step Functions': ['Aws Step Function', 'Aws Batch Processing'],
        'SageMaker': ['Sagemaker', 'Aws Sagemaker'],
        'Bedrock': ['Amazon Bedrock', 'Bedrock Data Automation'],
        'DynamoDB': ['Dynamodb'],
        'RDS/Aurora': ['Rds', 'Aws Aurora'],
        'OpenSearch': ['Opensearch'],
        'API Gateway': ['Aws Api Gateway'],
        'EventBridge/SQS': ['Aws Eventbridge', 'Sqs'],
        'Networking (VPC/Route53/ELB)': ['Route53', 'Elb', 'Vpc/Networking'],
        'CloudFormation': ['Cloudformation'],
        'Secrets Manager': ['Aws Secrets Manager'],
        'Migration (DMS/AppFlow)': ['Aws Dms', 'Aws Appflow', 'Aws Data Brew']
    }

    consolidated_counts = {}
    for display_name, keywords in aws_mapping.items():
        total_count = 0
        for key_in_json, count in skills_data.items():
            if key_in_json.lower() in [k.lower() for k in keywords]:
                total_count += count
        if total_count > 0:
            consolidated_counts[display_name] = total_count

    filtered_data = {}
    for k, v in consolidated_counts.items():
        pct = (v / aws_total_count) * 100
        if pct >= min_threshold:
            filtered_data[k] = pct

    sorted_aws = dict(sorted(filtered_data.items(), key=lambda item: item[1]))
    labels = list(sorted_aws.keys())
    values = list(sorted_aws.values())

    fig = go.Figure(go.Bar(
        x=values,
        y=labels,
        orientation='h',
        text=values,
        textposition='outside',
        texttemplate='<b>%{x:.1f}%</b>',
        hoverinfo='none',
        marker=dict(
            color=values,
            colorscale=THEME['colorscale'],
            showscale=False,
            cmin=0,
            cmax=max(values)
        )
    ))

    fig.update_layout(
        title=dict(
            text='<b>Employers prioritize Data Access & GenAI APIs over custom Model Training</b><br><span style="font-size:16px; color:gray">Adoption rate of specific AWS services among data-related vacancies (Data for EU, 30 Jan)</span>',
            font=dict(family="Arial", size=24, color='#2c3e50'),
            x=0.5,
            y=0.95
        ),
        paper_bgcolor='white',
        plot_bgcolor='white',
        width=1000,
        height=600,
        margin=dict(l=20, r=80, t=100, b=20),
        yaxis=dict(
            showgrid=False,
            showline=False,
            tickfont=dict(family="Arial", size=18, color='#34495e'),
            ticksuffix='  ',
            automargin=True
        ),
        xaxis=dict(
            showgrid=False,
            showline=False,
            showticklabels=False,
            zeroline=False,
            range=[0, max(values or [100]) * 1.15]
        ),
        bargap=0.25
    )

    fig.add_annotation(
        text=f"Based on {aws_total_count} vacancies that explicitly mention 'AWS'",
        xref="paper", yref="paper",
        x=0, y=-0.05,
        showarrow=False,
        font=dict(size=12, color="#95a5a6"),
        xanchor='left'
    )

    return fig



def plot_skills_heatmap(data_exploded, top_n=10, specific_skills=None, **kwargs):
    """Generates a heatmap visualizing the saturation of specific technical skills across different seniority levels."""
    if specific_skills:
        target_skills = specific_skills
        title_text = '<b>Skill Saturation: Custom Selection</b>'
    else:
        target_skills = data_exploded['normalized_skills'].value_counts().head(top_n).index.tolist()
        title_text = '<b>Skill Saturation by Seniority Level</b>'

    heatmap_data = []
    levels = ['Junior', 'Middle', 'Senior']

    for level in levels:
        level_df = data_exploded[data_exploded['seniority'] == level]
        unique_jobs_count = level_df.index.nunique()

        if unique_jobs_count == 0:
            continue

        counts = level_df['normalized_skills'].value_counts()

        row = {'Level': level}
        for skill in target_skills:
            skill_mentions = counts.get(skill, 0)
            pct = (skill_mentions / unique_jobs_count) * 100
            row[skill] = pct

        heatmap_data.append(row)

    hm_df = pd.DataFrame(heatmap_data).set_index('Level')
    existing_cols = [col for col in target_skills if col in hm_df.columns]
    hm_df = hm_df[existing_cols]

    fig = go.Figure(data=go.Heatmap(
        z=hm_df.values,
        x=hm_df.columns,
        y=hm_df.index,
        colorscale='Viridis',
        texttemplate="%{z:.1f}%",
        textfont={"size": 14},
        hoverinfo='none',
        showscale=False
    ))

    layout_config = dict(
        title=dict(
            text='<b>Career growth demands a shift from local analysis to Cloud & MLOps</b><br><span style="font-size:16px; color:gray">Skill saturation by seniority: % of vacancies requiring specific skills (Data for EU, 30 Jan)</span>',
            font=dict(family="Arial", size=28, color='#2c3e50'),
            x=0.5,
            y=0.95
        ),
        width=1000,
        height=600,
        paper_bgcolor='white',
        plot_bgcolor='white',
        margin=dict(l=20, r=80, t=100, b=20),
        xaxis=dict(
            tickfont=dict(family="Arial", size=18, color='#34495e'),
            tickangle=-45,
            ticksuffix='  ',
            showgrid=False,
            showline=False,
            zeroline=False
        ),
        yaxis=dict(
            tickfont=dict(family="Arial", size=18, color='#34495e'),
            ticksuffix='  ',
            showgrid=False,
            showline=False,
            zeroline=False,
            automargin=True
        )
    )

    layout_config.update(kwargs)

    fig.update_layout(**layout_config)

    return fig



def plot_combined_visualization_battle(df, total_vacancies):
    """Generates a ranked horizontal bar chart comparing the market demand for Business Intelligence tools versus Python visualization libraries."""
    skills_counts = df["normalized_skills"].value_counts().to_dict()

    tools_config = {
        'Python': {
            'keywords': {
                'Matplotlib': ['Matplotlib'],
                'Seaborn': ['Seaborn'],
                'Plotly': ['Plotly'],
                'Altair': ['Altair'],
                'Bokeh': ['Bokeh']
            },
            'color': '#34495e'
        },
        'BI Tool': {
            'keywords': {
                'Power BI': ['Power Bi', 'Powerbi', 'Microsoft Power Bi'],
                'Tableau': ['Tableau'],
                'Looker': ['Looker', 'Google Looker'],
                'Qlik': ['Qlik', 'Qlikview', 'Qliksense'],
                'Metabase': ['Metabase'],
                'Superset': ['Superset', 'Apache Superset'],
                'Grafana': ['Grafana']
            },
            'color': '#1abc9c'
        }
    }

    plot_data = []

    for category, config in tools_config.items():
        for tool_name, keywords in config['keywords'].items():
            count = 0
            for k, v in skills_counts.items():
                if k.lower() in [key.lower() for key in keywords]:
                    count += v

            if count > 0:
                pct = (count / total_vacancies) * 100
                plot_data.append({
                    'name': tool_name,
                    'value': pct,
                    'category': category,
                    'color': config['color']
                })

    plot_data.sort(key=lambda x: x['value'])

    names = [item['name'] for item in plot_data]
    values = [item['value'] for item in plot_data]
    colors = [item['color'] for item in plot_data]

    fig = go.Figure()

    fig.add_trace(go.Bar(
        x=values,
        y=names,
        orientation='h',
        text=values,
        textposition='outside',
        texttemplate='<b>%{x:.1f}%</b>',
        hoverinfo='y+x',
        marker=dict(
            color=colors,
            showscale=False
        )
    ))

    fig.update_layout(
        title=dict(
            text='<b>Business Intelligence tools outperform Python libraries in the reporting layer</b><br><span style="font-size:16px; color:gray">Market demand for Python Libraries (<span style="color:#34495e">●</span>) vs BI Tools (<span style="color:#1abc9c">●</span>) (Data for EU, 30 Jan)</span>',
            font=dict(family="Arial", size=24, color='#2c3e50'),
            x=0.5,
            y=0.95
        ),
        paper_bgcolor='white',
        plot_bgcolor='white',
        width=1000,
        height=600,
        margin=dict(l=20, r=80, t=100, b=40),
        xaxis=dict(
            showgrid=False,
            showline=False,
            showticklabels=False,
            zeroline=False,
            range=[0, max(values) * 1.15]
        ),
        yaxis=dict(
            tickfont=dict(family="Arial", size=18, color='#34495e'),
            ticksuffix='  ',
            automargin=True
        ),
        bargap=0.25
    )

    fig.add_annotation(
        text=f"Based on analysis of {total_vacancies} job descriptions",
        xref="paper", yref="paper",
        x=0, y=-0.08,
        showarrow=False,
        font=dict(size=12, color="#95a5a6"),
        xanchor='left'
    )

    return fig



def plot_ml_stack_trellis(df, total_vacancies):
    """Generates a trellis chart displaying adoption rates across Deep Learning, Classic ML, and GenAI frameworks."""
    skills_counts = df["normalized_skills"].explode().value_counts().to_dict()

    raw_mapping = {
        'Deep Learning': {
            'tools': ['Pytorch', 'Tensorflow'],
            'color': '#2c3e50'
        },
        'Classic ML': {
            'tools': ['Scikit-Learn', 'XGBoost', 'Lightgbm', 'Catboost', 'Statsmodels'],
            'color': '#1abc9c'
        },
        'GenAI & Orchestration': {
            'tools': ['Langchain', 'Openai', 'Huggingface', 'Spacy', 'Nltk', 'Llamaindex'],
            'color': '#8e44ad'
        }
    }

    final_mapping = {}

    for cat_name, config in raw_mapping.items():
        valid_tools = []
        for tool_key in config['tools']:
            count = 0
            for skill, val in skills_counts.items():
                if str(skill).lower() == tool_key.lower():
                    count += val

            if count > 0:
                pct = (count / total_vacancies) * 100
                if pct > 2.0:
                    valid_tools.append(tool_key)

        if valid_tools:
            final_mapping[cat_name] = {
                'tools': valid_tools,
                'color': config['color']
            }

    categories_order = list(final_mapping.keys())

    tools_per_category = [len(final_mapping[cat]['tools']) for cat in categories_order]
    total_tools = sum(tools_per_category)

    if total_tools == 0:
        return go.Figure()

    row_heights = [count / total_tools for count in tools_per_category]

    fig = make_subplots(
        rows=len(categories_order), cols=1,
        shared_xaxes=True,
        vertical_spacing=0.14,
        subplot_titles=categories_order,
        row_heights=row_heights
    )

    max_pct = 0

    for i, cat_name in enumerate(categories_order):
        config = final_mapping[cat_name]
        tools_list = config['tools']

        cat_data = []
        for tool_key in tools_list:
            count = 0
            found_name = tool_key
            for skill, val in skills_counts.items():
                if str(skill).lower() == tool_key.lower():
                    count += val
                    if str(skill).lower() == 'pytorch': found_name = 'PyTorch'
                    if str(skill).lower() == 'tensorflow': found_name = 'TensorFlow'
                    if str(skill).lower() == 'scikit-learn': found_name = 'Scikit-Learn'
                    if str(skill).lower() == 'openai': found_name = 'OpenAI API'
                    if str(skill).lower() == 'huggingface': found_name = 'Hugging Face'
                    if str(skill).lower() == 'xgboost': found_name = 'XGBoost'
                    if str(skill).lower() == 'langchain': found_name = 'LangChain'

            pct = (count / total_vacancies) * 100
            cat_data.append({'tool': found_name, 'value': pct})
            if pct > max_pct: max_pct = pct

        cat_data.sort(key=lambda x: x['value'])

        fig.add_trace(
            go.Bar(
                x=[d['value'] for d in cat_data],
                y=[d['tool'] for d in cat_data],
                orientation='h',
                marker=dict(color=config['color']),
                text=[d['value'] for d in cat_data],
                textposition='outside',
                texttemplate='<b>%{x:.1f}%</b>',
                hoverinfo='none',
                showlegend=False
            ),
            row=i+1, col=1
        )

    fig.update_layout(
        title=dict(
            text='<b>Deep Learning has overtaken Classic ML as the primary market requirement</b><br><span style="font-size:16px; color:gray">Adoption rates of AI libraries: Deep Learning, Classic ML, and GenAI (Data for EU, 30 Jan)</span>',
            font=dict(family="Arial", size=24, color='#2c3e50'),
            x=0.5, y=0.95
        ),
        paper_bgcolor='white',
        plot_bgcolor='white',
        width=1000,
        height=600,
        margin=dict(l=20, r=80, t=130, b=40),
        bargap=0.2
    )

    fig.update_xaxes(
        showgrid=False,
        zeroline=False,
        showticklabels=False,
        range=[0, max_pct * 1.25]
    )

    fig.update_yaxes(
        showgrid=False,
        showline=False,
        tickfont=dict(family="Arial", size=18, color='#34495e'),
        ticksuffix='  ',
        automargin=True
    )

    fig.update_annotations(
        font=dict(family="Arial", size=18, color='#2c3e50', weight='bold'),
        x=0, xanchor='left',
        yshift=10
    )

    fig.add_annotation(
        text=f"Based on analysis of {total_vacancies} job descriptions",
        xref="paper", yref="paper",
        x=0, y=-0.07,
        showarrow=False,
        font=dict(size=12, color="#95a5a6"), xanchor='left',
        yshift=0
    )

    return fig


def plot_engineering_stack_trellis(df, total_vacancies):
    """Generates a trellis chart displaying adoption rates of MLOps and engineering tools categorized by infrastructure, orchestration, and lifecycle."""
    skills_counts = df["normalized_skills"].explode().value_counts().to_dict()

    def get_count(names):
        return sum(skills_counts.get(n, 0) for n in names)

    raw_mapping = {
        'Infrastructure & Containers': {
            'tools': ['Docker', 'Kubernetes', 'Terraform'],
            'color': '#34495e'
        },
        'Orchestration & Data Ops': {
            'tools': ['Airflow', 'Dbt'],
            'color': '#e67e22'
        },
        'Dev & Model Lifecycle': {
            'tools': ['Git', 'Ci/Cd', 'Fastapi', 'Mlflow'],
            'color': '#16a085'
        }
    }

    final_mapping = {}
    for cat_name, config in raw_mapping.items():
        valid_tools = []
        for tool_key in config['tools']:
            count = 0
            if tool_key == 'Airflow':
                count = get_count(['Airflow', 'Apache Airflow'])
            elif tool_key == 'Ci/Cd':
                count = get_count(['Ci/Cd', 'Ci/Cd Pipelines', 'Continuous Integration', 'Continuous Deployment'])
            else:
                count = skills_counts.get(tool_key, 0)

            pct = (count / total_vacancies) * 100
            if pct > 2.0:
                valid_tools.append((tool_key, pct))

        if valid_tools:
            final_mapping[cat_name] = {
                'tools': sorted(valid_tools, key=lambda x: x[1]),
                'color': config['color']
            }

    categories_order = list(final_mapping.keys())
    tools_per_category = [len(final_mapping[cat]['tools']) for cat in categories_order]
    total_tools_count = sum(tools_per_category)
    row_heights = [count / total_tools_count for count in tools_per_category]

    fig = make_subplots(
        rows=len(categories_order), cols=1,
        shared_xaxes=True,
        vertical_spacing=0.14,
        subplot_titles=categories_order,
        row_heights=row_heights
    )

    max_pct = 0
    for i, cat_name in enumerate(categories_order):
        config = final_mapping[cat_name]
        data = config['tools']

        display_names = {
            'Fastapi': 'FastAPI', 'Ci/Cd': 'CI/CD', 'Dbt': 'dbt', 'Mlflow': 'MLflow'
        }

        fig.add_trace(
            go.Bar(
                x=[d[1] for d in data],
                y=[display_names.get(d[0], d[0]) for d in data],
                orientation='h',
                marker=dict(color=config['color']),
                text=[d[1] for d in data],
                textposition='outside',
                texttemplate='<b>%{x:.1f}%</b>',
                hoverinfo='none',
                showlegend=False
            ),
            row=i + 1, col=1
        )
        curr_max = max([d[1] for d in data])
        if curr_max > max_pct: max_pct = curr_max

    fig.update_layout(
        title=dict(
            text='<b>Airflow and Docker lead the engineering side of Data Science</b><br><span style="font-size:16px; color:gray">Adoption of Infrastructure, Orchestration, and DevOps tools (Data for EU, 30 Jan)</span>',
            font=dict(family="Arial", size=24, color='#2c3e50'),
            x=0.5, y=0.95
        ),
        paper_bgcolor='white', plot_bgcolor='white',
        width=1000, height=650,
        margin=dict(l=20, r=80, t=130, b=40),
        bargap=0.25
    )

    fig.update_xaxes(showgrid=False, zeroline=False, showticklabels=False, range=[0, max_pct * 1.25])

    fig.update_yaxes(
        showgrid=False,
        showline=False,
        tickfont=dict(family="Arial", size=18, color='#34495e'),
        ticksuffix='  ',
        automargin=True
    )

    fig.update_annotations(
        font=dict(family="Arial", size=18, color='#2c3e50', weight='bold'),
        x=0, xanchor='left',
        yshift=15
    )

    fig.add_annotation(
        text=f"Based on analysis of {total_vacancies} job descriptions",
        xref="paper", yref="paper",
        x=0, y=-0.07,
        showarrow=False,
        font=dict(size=12, color="#95a5a6"),
        xanchor='left',
        yshift=0
    )

    return fig
