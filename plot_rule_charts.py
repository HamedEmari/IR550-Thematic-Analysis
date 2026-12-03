"""IR550 plots: themes, country grouped bars, institution dot plot, partner heatmap.
Run from IR repository root: python plot_rule_charts.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

DATA = Path('data')
RESULTS = Path('results')
RESULTS.mkdir(parents=True, exist_ok=True)


def entity_table(category, limit=15):
    df = pd.read_csv(DATA / f'rule_{category}_by_company.csv').set_index('entity')
    df = df.apply(pd.to_numeric, errors='coerce').fillna(0)
    df = df.loc[df.sum(axis=1).sort_values(ascending=False).head(limit).index]
    return df


def country_bars(limit=12):
    df = entity_table('countries', limit)
    if df.empty:
        return
    ax = df.iloc[::-1].plot.barh(figsize=(11, max(5, 0.57 * len(df))), width=0.8)
    ax.set_xlabel('Passages mentioning country')
    ax.set_ylabel('')
    ax.set_title('Country mentions by publishing company (rule-based)')
    ax.legend(title='Publishing company', bbox_to_anchor=(1.02, 1), loc='upper left')
    ax.grid(axis='x', alpha=0.2)
    fig = ax.get_figure()
    fig.tight_layout()
    fig.savefig(RESULTS / 'rule_countries_grouped_bars.png', dpi=180)
    plt.close(fig)


def institution_dots(limit=20):
    df = entity_table('institutions', limit)
    if df.empty:
        return
    fig, ax = plt.subplots(figsize=(11, max(5, 0.43 * len(df))))
    for company in df.columns:
        values = df[company].to_numpy()
        mask = values > 0
        y = np.arange(len(df))[mask]
        ax.scatter(values[mask], y, s=65, label=company, alpha=0.85)
    ax.set_yticks(np.arange(len(df)), df.index)
    ax.invert_yaxis()
    ax.set_xlim(left=0)
    ax.set_xlabel('Passages mentioning institution')
    ax.set_title('Institution mentions by publishing company (rule-based)')
    ax.grid(axis='x', alpha=0.2)
    ax.legend(title='Publishing company', bbox_to_anchor=(1.02, 1), loc='upper left')
    fig.tight_layout()
    fig.savefig(RESULTS / 'rule_institutions_dot_plot.png', dpi=180)
    plt.close(fig)


def partner_heatmap(limit=20):
    df = entity_table('partners', limit)
    if df.empty:
        return

    fig, ax = plt.subplots(figsize=(10, max(5, 0.38 * len(df))))

    # Make zero values transparent
    masked_data = np.ma.masked_equal(df.to_numpy(), 0)

    # Configure color map
    cmap = plt.colormaps["viridis"].copy()
    cmap.set_bad((1, 1, 1, 0))

    # Plot heatmap
    im = ax.imshow(
        masked_data,
        aspect='auto',
        cmap=cmap,
        vmin=1
    )

    ax.set_xticks(
        range(len(df.columns)),
        df.columns,
        rotation=35,
        ha='right'
    )

    ax.set_yticks(range(len(df.index)), df.index)

    ax.set_title(
        'Organizations identified as partners (rule-based)'
    )

    fig.colorbar(
        im,
        ax=ax,
        label='Passages mentioning entity'
    )

    fig.tight_layout()

    fig.savefig(
        RESULTS / 'rule_partners_by_company.png',
        dpi=180
    )

    plt.close(fig)


def theme_bars():
    df = pd.read_csv(DATA / 'rule_themes_by_company.csv').set_index('company')
    counts = df.drop(columns='passages')
    pct = counts.div(df['passages'], axis=0).mul(100)
    ax = pct.plot.bar(figsize=(10, 5))
    ax.set_ylabel('Share of company passages (%)')
    ax.set_title('Rule-based themes by publishing company')
    ax.legend(title='Theme', bbox_to_anchor=(1.02, 1), loc='upper left')
    fig = ax.get_figure()
    fig.tight_layout()
    fig.savefig(RESULTS / 'rule_themes_by_company.png', dpi=180)
    plt.close(fig)


def main():
    theme_bars()
    country_bars()
    institution_dots()
    partner_heatmap()
    print('Saved: results/rule_countries_grouped_bars.png')
    print('Saved: results/rule_institutions_dot_plot.png')
    print('Also updated theme and partner charts.')


if __name__ == '__main__':
    main()
