#!/usr/bin/env python
# coding: utf-8

# # Network analysis on global trade data
# 
# ## FAOSTAT rice vs wheat trade

# In[ ]:


import math
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt

pd.set_option('display.max_columns', None)


# In[ ]:


import importlib.util
import subprocess
import sys

if importlib.util.find_spec('powerlaw') is None:
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'powerlaw'])


# In[ ]:


from collections import Counter
import numpy as np
from operator import itemgetter
import powerlaw as pwl


# # Data prep

# ### Load the trade data
# 
# - Use the FAOSTAT detailed trade matrix file already in this project folder.
# - Keep preprocessing memory-safe by reading the large CSV in chunks.
# - Use one consistent criterion throughout the notebook:
#   - `Element = "Export value"`
#   - `Unit = "1000 USD"`

# In[ ]:


TRADE_PATH = 'Trade_DetailedTradeMatrix_E_All_Data_(Normalized).csv'
EDGE_OUTPUT_PATH = 'outputs/edge_list_year_item.csv'
GLOBAL_OUTPUT_PATH = 'outputs/global_metrics_rice_wheat.csv'
LOCAL_OUTPUT_PATH = 'outputs/local_metrics_rice_wheat.csv'
WORLD_PATH = 'zip://outputs/ne_110m_admin_0_countries.zip'

ELEMENT_FILTER = 'Export value'
UNIT_FILTER = '1000 USD'
CHUNK_SIZE = 200_000

rice_items = {
    'Rice',
    'Rice, broken',
    'Rice, milled',
    'Rice, milled (husked)',
    'Rice, paddy (rice milled equivalent)',
    'Husked rice',
    'Bran of rice',
}

wheat_items = {
    'Wheat',
    'Wheat and meslin flour',
    'Bran of wheat',
}

item_group_lookup = {item: 'rice' for item in rice_items}
item_group_lookup.update({item: 'wheat' for item in wheat_items})

usecols = [
    'Reporter Country Code (M49)',
    'Reporter Countries',
    'Partner Country Code (M49)',
    'Partner Countries',
    'Item',
    'Element',
    'Year',
    'Unit',
    'Value',
]


def normalize_m49(value: object) -> str | None:
    if pd.isna(value):
        return None
    value_str = str(value).replace("'", '').strip()
    if not value_str or value_str.lower() == 'nan':
        return None
    digits_only = ''.join(ch for ch in value_str if ch.isdigit())
    if not digits_only:
        return None
    return digits_only.zfill(3)


filtered_chunks = []

for chunk in pd.read_csv(
    TRADE_PATH,
    encoding='ISO-8859-1',
    usecols=usecols,
    chunksize=CHUNK_SIZE,
):
    chunk = chunk[
        (chunk['Element'] == ELEMENT_FILTER)
        & (chunk['Unit'] == UNIT_FILTER)
        & (chunk['Item'].isin(item_group_lookup))
        & (chunk['Value'] > 0)
    ].copy()

    if chunk.empty:
        continue

    chunk['item_group'] = chunk['Item'].map(item_group_lookup)
    chunk['source'] = chunk['Reporter Countries']
    chunk['target'] = chunk['Partner Countries']
    chunk['source_iso3'] = chunk['Reporter Country Code (M49)'].map(normalize_m49)
    chunk['target_iso3'] = chunk['Partner Country Code (M49)'].map(normalize_m49)
    chunk['year'] = chunk['Year'].astype(int)
    chunk['weight'] = chunk['Value'].astype(float)

    chunk = chunk[
        [
            'year',
            'item_group',
            'source',
            'target',
            'source_iso3',
            'target_iso3',
            'weight',
        ]
    ]

    chunk = chunk.dropna(subset=['source', 'target', 'source_iso3', 'target_iso3', 'weight'])
    filtered_chunks.append(chunk)

edge_list = pd.concat(filtered_chunks, ignore_index=True)
edge_list = (
    edge_list.groupby(
        ['year', 'item_group', 'source', 'target', 'source_iso3', 'target_iso3'],
        as_index=False,
    )['weight']
    .sum()
)
edge_list = edge_list.sort_values(['item_group', 'year', 'source', 'target']).reset_index(drop=True)

edge_list.head()


# ### Create an edge list
# 
# #### The final data format: year | item_group | source | target | source_iso3 | target_iso3 | weight

# In[ ]:


edge_list


# In[ ]:


edge_list.groupby(['item_group', 'year']).agg(
    n_links=('weight', 'size'),
    total_amount=('weight', 'sum')
).reset_index().head(20)


# In[ ]:


edge_list.to_csv(EDGE_OUTPUT_PATH, index=False)


# ### Create a node data table from the trade network
# 
# #### The project version keeps the professor demo's node step, but builds nodes directly from the trade network before geographic merging.

# In[ ]:


source_nodes = edge_list[['source', 'source_iso3']].drop_duplicates().rename(
    columns={'source': 'Area', 'source_iso3': 'Area_Cd'}
)
source_nodes['role'] = 'reporter'

source_nodes.head()


# In[ ]:


target_nodes = edge_list[['target', 'target_iso3']].drop_duplicates().rename(
    columns={'target': 'Area', 'target_iso3': 'Area_Cd'}
)
target_nodes['role'] = 'partner'

target_nodes.head()


# In[ ]:


merged_df = pd.concat([source_nodes, target_nodes], ignore_index=True)
merged_df = merged_df.drop_duplicates(subset=['Area', 'Area_Cd']).reset_index(drop=True)
node = merged_df.copy()


# In[ ]:


node = node.rename(columns={'Area': 'country', 'Area_Cd': 'country_code'})
node


# In[ ]:


node


# # Analysis
# 
# - density
# - out-degree, in-degree
# - degree distribution
# - network visualization
# - world flow map

# In[ ]:


global_results = []
local_results = []

years = sorted(edge_list['year'].unique())
item_groups = ['rice', 'wheat']

for item_group in item_groups:
    for year in years:
        subset = edge_list[
            (edge_list['item_group'] == item_group)
            & (edge_list['year'] == year)
        ].copy()

        if subset.empty:
            continue

        g_loop = nx.from_pandas_edgelist(
            subset,
            source='source',
            target='target',
            edge_attr=['weight', 'source_iso3', 'target_iso3'],
            create_using=nx.DiGraph(),
        )

        node_lookup_loop = pd.concat(
            [
                subset[['source', 'source_iso3']].rename(
                    columns={'source': 'country', 'source_iso3': 'country_code'}
                ),
                subset[['target', 'target_iso3']].rename(
                    columns={'target': 'country', 'target_iso3': 'country_code'}
                ),
            ],
            ignore_index=True,
        ).drop_duplicates(subset=['country'])

        node_attr_loop = node_lookup_loop.set_index('country').to_dict('index')
        nx.set_node_attributes(g_loop, node_attr_loop)

        density = nx.density(g_loop)
        n_nodes = g_loop.number_of_nodes()
        n_edges = g_loop.number_of_edges()
        total_amount = subset['weight'].sum()

        global_results.append(
            {
                'item_group': item_group,
                'year': year,
                'density': density,
                'n_nodes': n_nodes,
                'n_edges': n_edges,
                'total_amount': total_amount,
            }
        )

        in_degree = dict(g_loop.in_degree())
        out_degree = dict(g_loop.out_degree())
        weighted_in_degree = dict(g_loop.in_degree(weight='weight'))
        weighted_out_degree = dict(g_loop.out_degree(weight='weight'))

        for country in g_loop.nodes():
            country_code = g_loop.nodes[country].get('country_code')
            local_results.append(
                {
                    'item_group': item_group,
                    'year': year,
                    'country': country,
                    'country_code': country_code,
                    'in_degree': in_degree.get(country, 0),
                    'out_degree': out_degree.get(country, 0),
                    'weighted_in_degree': weighted_in_degree.get(country, 0.0),
                    'weighted_out_degree': weighted_out_degree.get(country, 0.0),
                }
            )

global_metrics = pd.DataFrame(global_results)
local_metrics = pd.DataFrame(local_results)

global_metrics.to_csv(GLOBAL_OUTPUT_PATH, index=False)
local_metrics.to_csv(LOCAL_OUTPUT_PATH, index=False)


# In[ ]:


global_metrics.head()


# In[ ]:


local_metrics.head()


# In[ ]:


import matplotlib.pyplot as plt

rice_density = (
    global_metrics[global_metrics["item_group"] == "rice"]
    .sort_values("year")
)

plt.figure(figsize=(12, 5))
plt.plot(rice_density["year"], rice_density["density"], marker="o")
plt.xlabel("Year", fontsize=14)
plt.ylabel("Network Density", fontsize=14)
plt.title("Rice Trade Network Density by Year", fontsize=16)
plt.grid(True)
plt.tight_layout()
plt.show()


# In[ ]:


import matplotlib.pyplot as plt

wheat_density = (
    global_metrics[global_metrics["item_group"] == "wheat"]
    .sort_values("year")
)

plt.figure(figsize=(12, 5))
plt.plot(wheat_density["year"], wheat_density["density"], marker="o")
plt.xlabel("Year", fontsize=14)
plt.ylabel("Network Density", fontsize=14)
plt.title("Wheat Trade Network Density by Year", fontsize=16)
plt.grid(True)
plt.tight_layout()
plt.show()


# In[ ]:


import matplotlib.pyplot as plt

density_plot_df = global_metrics.copy()
density_plot_df = density_plot_df.sort_values(["item_group", "year"])

rice_density = density_plot_df[density_plot_df["item_group"] == "rice"]
wheat_density = density_plot_df[density_plot_df["item_group"] == "wheat"]

event_markers = {
    2020: "COVID-19",
    2022: "Russia-Ukraine war",
}

plt.figure(figsize=(12, 5))

plt.plot(
    rice_density["year"],
    rice_density["density"],
    marker="o",
    label="Rice"
)

plt.plot(
    wheat_density["year"],
    wheat_density["density"],
    marker="o",
    label="Wheat"
)

for event_year, event_label in event_markers.items():
    plt.axvline(event_year, color="gray", linestyle="--", linewidth=1.2, alpha=0.8)

plt.xlabel("Year", fontsize=14)
plt.ylabel("Network Density", fontsize=14)
plt.title("Network Density by Year: Rice vs Wheat", fontsize=16)
plt.grid(True)
plt.legend()

ymin, ymax = plt.ylim()
for event_year, event_label in event_markers.items():
    plt.text(
        event_year + 0.1,
        ymax - (ymax - ymin) * 0.03,
        event_label,
        rotation=90,
        va="top",
        ha="left",
        fontsize=10,
        color="dimgray",
    )

plt.tight_layout()
plt.show()


# ### Additional yearly comparison trends
# 

# In[ ]:


import matplotlib.pyplot as plt

nodes_plot_df = global_metrics.copy()
nodes_plot_df = nodes_plot_df.sort_values(["item_group", "year"])

rice_nodes = nodes_plot_df[nodes_plot_df["item_group"] == "rice"]
wheat_nodes = nodes_plot_df[nodes_plot_df["item_group"] == "wheat"]

event_markers = {
    2020: "COVID-19",
    2022: "Russia-Ukraine war",
}

plt.figure(figsize=(12, 5))

plt.plot(
    rice_nodes["year"],
    rice_nodes["n_nodes"],
    marker="o",
    label="Rice"
)

plt.plot(
    wheat_nodes["year"],
    wheat_nodes["n_nodes"],
    marker="o",
    label="Wheat"
)

for event_year, event_label in event_markers.items():
    plt.axvline(event_year, color="gray", linestyle="--", linewidth=1.2, alpha=0.8)

plt.xlabel("Year", fontsize=14)
plt.ylabel("Number of Nodes", fontsize=14)
plt.title("Number of Nodes by Year: Rice vs Wheat", fontsize=16)
plt.grid(True)
plt.legend()

ymin, ymax = plt.ylim()
for event_year, event_label in event_markers.items():
    plt.text(
        event_year + 0.1,
        ymax - (ymax - ymin) * 0.03,
        event_label,
        rotation=90,
        va="top",
        ha="left",
        fontsize=10,
        color="dimgray",
    )

plt.tight_layout()
plt.show()


# In[ ]:


import matplotlib.pyplot as plt

amount_plot_df = global_metrics.copy()
amount_plot_df = amount_plot_df.sort_values(["item_group", "year"])

rice_amount = amount_plot_df[amount_plot_df["item_group"] == "rice"]
wheat_amount = amount_plot_df[amount_plot_df["item_group"] == "wheat"]

event_markers = {
    2020: "COVID-19",
    2022: "Russia-Ukraine war",
}

plt.figure(figsize=(12, 5))

plt.plot(
    rice_amount["year"],
    rice_amount["total_amount"],
    marker="o",
    label="Rice"
)

plt.plot(
    wheat_amount["year"],
    wheat_amount["total_amount"],
    marker="o",
    label="Wheat"
)

for event_year, event_label in event_markers.items():
    plt.axvline(event_year, color="gray", linestyle="--", linewidth=1.2, alpha=0.8)

plt.xlabel("Year", fontsize=14)
plt.ylabel("Total Trade Amount (1000 USD)", fontsize=14)
plt.title("Total Trade Amount by Year: Rice vs Wheat", fontsize=16)
plt.grid(True)
plt.legend()

ymin, ymax = plt.ylim()
for event_year, event_label in event_markers.items():
    plt.text(
        event_year + 0.1,
        ymax - (ymax - ymin) * 0.03,
        event_label,
        rotation=90,
        va="top",
        ha="left",
        fontsize=10,
        color="dimgray",
    )

plt.tight_layout()
plt.show()


# In[ ]:


selected_item_group = 'wheat'
selected_year = 2014

selected_link = edge_list[
    (edge_list['item_group'] == selected_item_group)
    & (edge_list['year'] == selected_year)
].copy()

selected_node_lookup = pd.concat(
    [
        selected_link[['source', 'source_iso3']].rename(
            columns={'source': 'country', 'source_iso3': 'country_code'}
        ),
        selected_link[['target', 'target_iso3']].rename(
            columns={'target': 'country', 'target_iso3': 'country_code'}
        ),
    ],
    ignore_index=True,
).drop_duplicates(subset=['country'])

g = nx.from_pandas_edgelist(
    selected_link,
    source='source',
    target='target',
    edge_attr=['weight', 'source_iso3', 'target_iso3'],
    create_using=nx.DiGraph(),
)

node_attr = selected_node_lookup.set_index('country').to_dict('index')
nx.set_node_attributes(g, node_attr)

weighted_out_degree = dict(g.out_degree(weight='weight'))
weighted_in_degree = dict(g.in_degree(weight='weight'))
betweenness = nx.betweenness_centrality(g, normalized=True)

weighted_out_df = pd.DataFrame({
    'country': list(weighted_out_degree.keys()),
    'weighted_out_degree': list(weighted_out_degree.values())
})

weighted_in_df = pd.DataFrame({
    'country': list(weighted_in_degree.keys()),
    'weighted_in_degree': list(weighted_in_degree.values())
})

betweenness_df = pd.DataFrame({
    'country': list(betweenness.keys()),
    'betweenness_centrality': list(betweenness.values())
}).sort_values('betweenness_centrality', ascending=False)

comparison_df = weighted_out_df.merge(weighted_in_df, on='country', how='outer')
comparison_df = comparison_df.merge(betweenness_df, on='country', how='outer')
comparison_df = comparison_df.fillna(0)

selected_link.head()


# In[ ]:


top_exporters = comparison_df.sort_values('weighted_out_degree', ascending=False).head(10)
top_importers = comparison_df.sort_values('weighted_in_degree', ascending=False).head(10)
top_bridges = comparison_df.sort_values('betweenness_centrality', ascending=False).head(10)

print("Top 10 Exporters")
display(top_exporters)

print("Top 10 Importers")
display(top_importers)

print("Top 10 Betweenness Centrality")
display(top_bridges)


# In[ ]:


top_bridges = comparison_df.sort_values(
    'betweenness_centrality', ascending=False
).head(10)

plt.figure(figsize=(10, 6))
plt.barh(top_bridges['country'], top_bridges['betweenness_centrality'])
plt.gca().invert_yaxis()
plt.xlabel('Betweenness Centrality')
plt.ylabel('Country')
plt.title(f'Top 10 Betweenness Centrality: {selected_item_group.title()} {selected_year}')
plt.show()


# In[ ]:


top10_betweenness = betweenness_df.head(10).reset_index(drop=True).copy()
top10_betweenness.index = top10_betweenness.index + 1
top10_betweenness


# ### Betweenness-centrality-based network visualization
# 
# Build a cleaner network graph for the selected item group and year using the top countries by betweenness centrality.
# 

# In[ ]:


top_n_betweenness = 15
top_betweenness_nodes = betweenness_df.head(top_n_betweenness)['country'].tolist()
g_betweenness = g.subgraph(top_betweenness_nodes).copy()

betweenness_sizes = []
for node in g_betweenness.nodes():
    score = betweenness.get(node, 0.0)
    betweenness_sizes.append(600 + 6000 * score)

plt.figure(figsize=(14, 10))
pos = nx.spring_layout(g_betweenness, seed=42, k=0.85, iterations=300)

nx.draw_networkx_edges(
    g_betweenness,
    pos=pos,
    alpha=0.35,
    width=1.2,
    edge_color='gray',
    arrows=False
)

nx.draw_networkx_nodes(
    g_betweenness,
    pos=pos,
    node_size=betweenness_sizes,
    node_color='tomato',
    alpha=0.9,
    linewidths=0.8,
    edgecolors='white'
)

nx.draw_networkx_labels(
    g_betweenness,
    pos=pos,
    font_size=9,
    font_color='black',
    bbox=dict(facecolor='white', edgecolor='none', alpha=0.8, pad=0.2)
)

plt.title(
    f'{selected_year} {selected_item_group.title()} trade network by betweenness centrality (Top {top_n_betweenness})',
    fontsize=16
)
plt.axis('off')
plt.tight_layout()
plt.show()


# In[ ]:


# Obsolete duplicate selection block kept for reference only.
# The active selected_item_group / selected_year / selected_link setup now appears earlier
# before the exporter, importer, and betweenness ranking cells so the notebook runs
# top-to-bottom without dependency errors.


# In[ ]:


# Obsolete duplicate graph-setup block kept for reference only.
# The active definitions for selected_node_lookup, g, betweenness_df, and node_attr now
# appear earlier in the notebook before any ranking, plotting, or visualization cells.


# In[ ]:


g.nodes(data=True)


# In[ ]:


g.edges(data=True)


# In[ ]:


density = nx.density(g)
print('Network density:', density)


# In[ ]:


import matplotlib.pyplot as plt
import networkx as nx

# 1. weighted degree 기준으로 중요한 노드 고르기
weighted_degree_dict = dict(g.degree(weight="weight"))

top_n = 20
top_nodes = sorted(weighted_degree_dict, key=weighted_degree_dict.get, reverse=True)[:top_n]

# 2. top node만 남긴 subgraph
g_top = g.subgraph(top_nodes).copy()

# 3. top graph 안에서 다시 weighted degree 계산
top_weighted_degree = dict(g_top.degree(weight="weight"))

plt.figure(figsize=(14, 10))

# layout
pos = nx.spring_layout(g_top, seed=42, k=0.9, iterations=300)

# 4. 노드 크기 크게
node_sizes = [400 + top_weighted_degree[node] / 7000 for node in g_top.nodes()]

# 5. edge
nx.draw_networkx_edges(
    g_top,
    pos=pos,
    alpha=0.25,
    width=1.0,
    edge_color="gray",
    arrows=False
)

# 6. node
nx.draw_networkx_nodes(
    g_top,
    pos=pos,
    node_size=node_sizes,
    node_color="dodgerblue",
    alpha=0.9,
    linewidths=0.8,
    edgecolors="white"
)

# 7. 모든 노드 이름 표시
nx.draw_networkx_labels(
    g_top,
    pos=pos,
    font_size=9,
    font_color="black",
    bbox=dict(
        facecolor="white",
        edgecolor="none",
        alpha=0.75,
        pad=0.2
    )
)

plt.title(f"{selected_year} {selected_item_group.title()} trade network (Top {top_n} countries)", fontsize=17)
plt.axis("off")
plt.tight_layout()
plt.show()


# In[ ]:


deg = dict(g.degree()).values()
deg_distri = Counter(deg)

x = []
y = []
for i in sorted(deg_distri):
    x.append(i)
    y.append(deg_distri[i] / len(g))

plt.figure(figsize=(10, 7))
plt.plot(x, y)

plt.xlabel('degree $k$', fontsize=18)
plt.ylabel('$P(k)$', fontsize=18)
plt.xticks(fontsize=14)
plt.yticks(fontsize=14)
plt.yscale('log')
plt.xscale('log')
plt.show()


# In[ ]:


degree = list(deg)
pwl_distri = pwl.pdf(degree, bins=90)


# In[ ]:


fit_function = pwl.Fit(degree)
fit_function_fixmin = pwl.Fit(degree, xmin=max(2, min(degree)))


# In[ ]:


fig = plt.figure(figsize=(10, 7))

plt.plot(x, y, 'ro')

fig = pwl.plot_pdf([value for value in degree if value >= max(2, min(degree))], color='r', linewidth=2, label='Data')
fit_function_fixmin.power_law.plot_pdf(ax=fig, color='b', linestyle='-', linewidth=1, label='Fit')

fig.legend(fontsize=16)
plt.xticks(fontsize=14)
plt.yticks(fontsize=14)
plt.xlabel('Degree', fontsize=18)
plt.ylabel('$P(k)$', fontsize=18)
plt.show()


# In[ ]:


R, p = fit_function.distribution_compare('power_law', 'exponential', normalized_ratio=True)
print('Log-likelihood ratio:', R)
print('p-value:', p)

fig = plt.figure(figsize=(10, 7))
fig = pwl.plot_pdf([value for value in degree if value >= max(2, min(degree))], color='r', linewidth=2, label='Data')
fit_function_fixmin.exponential.plot_pdf(ax=fig, color='black', linestyle='-', linewidth=2, label='Fit')

fig.legend(fontsize=16)
plt.xticks(fontsize=14)
plt.yticks(fontsize=14)
plt.xlabel('degree $k$', fontsize=18)
plt.ylabel('$P(k)$', fontsize=18)
plt.show()


# # Degree

# In[ ]:


# Out-degree (edges going out of the node)
out_degree_dict = dict(g.out_degree(weight='weight'))

# In-degree (edges coming into the node)
in_degree_dict = dict(g.in_degree(weight='weight'))


# In[ ]:


nx.set_node_attributes(g, out_degree_dict, 'weighted_out_degree')
nx.set_node_attributes(g, in_degree_dict, 'weighted_in_degree')



# In[ ]:


sorted(out_degree_dict.items(), key=itemgetter(1), reverse=True)[:20]


# In[ ]:


sorted(in_degree_dict.items(), key=itemgetter(1), reverse=True)[:20]


# # Flow visualization on map

# In[ ]:


# Professor demo note:
# the original notebook first shows a Plotly example and then adapts the same pattern to trade data.
# Here we move directly to the project trade network so the notebook stays self-contained.

import plotly.graph_objects as go


# # My example
# 
# ## Fit my data have the same format as above
# #### (1) Node: name | lon | lat
# #### (2) Flow: start_lat | start_lon | end_lat | end_lon

# ### Load a new dataset with lon and lat info

# In[ ]:


import geopandas as gpd

# (1) Read polygon file

gdf = gpd.read_file(WORLD_PATH)

# (2) Get centroids of countries
gdf['centroid'] = gdf.geometry.centroid

# (3) Get lon and lat
gdf['lon'] = gdf['centroid'].x
gdf['lat'] = gdf['centroid'].y

# (4) Select columns

gdf = gdf[['ADMIN', 'ISO_N3', 'lon', 'lat']].copy()
gdf = gdf.rename(columns={'ADMIN': 'Area', 'ISO_N3': 'Area_Cd'})
gdf['Area_Cd'] = gdf['Area_Cd'].astype(str).str.zfill(3)
gdf = gdf.dropna(subset=['Area_Cd'])

gdf.head()


# ### Convert the node info of network to a dataframe

# In[ ]:


node_data = pd.DataFrame.from_dict(dict(g.nodes(data=True)), orient='index')

# Have node IDs as a column
node_data.reset_index(inplace=True)
node_data.rename(columns={'index': 'node', 'country_code': 'Area Code'}, inplace=True)
node_data


# ### Merge the node info with the centroid

# In[ ]:


merged_node = pd.merge(
    node_data,
    gdf,
    left_on=['Area Code'],
    right_on=['Area_Cd'],
    how='inner'
)
merged_node


# In[ ]:


merged_node


# ### Convert the edge info of network to a dataframe

# In[ ]:


edge_data = pd.DataFrame([
    {'source': u, 'target': v, **data}
    for u, v, data in g.edges(data=True)
])
edge_data


# ### Merge 'source' info with the centroid

# In[ ]:


merged_edge = pd.merge(
    edge_data,
    gdf,
    left_on=['source_iso3'],
    right_on=['Area_Cd'],
    how='inner'
)

merged_edge = merged_edge.drop(columns=['Area', 'Area_Cd'])
merged_edge = merged_edge.rename(columns={'lon': 'start_lon', 'lat': 'start_lat'})
merged_edge


# ### Merge 'target' info with the centroid

# In[ ]:


merged_edge = pd.merge(
    merged_edge,
    gdf,
    left_on=['target_iso3'],
    right_on=['Area_Cd'],
    how='inner'
)

merged_edge = merged_edge.drop(columns=['Area', 'Area_Cd'])
merged_edge = merged_edge.rename(columns={'lon': 'end_lon', 'lat': 'end_lat'})
merged_edge


# ## Visualization

# ### Animated world trade flow map by year
# 

# In[ ]:


animated_item_group = selected_item_group
animated_years = sorted(edge_list.loc[edge_list["item_group"] == animated_item_group, "year"].unique())

animated_frames = []

for year in animated_years:
    year_edges = edge_list[
        (edge_list["item_group"] == animated_item_group)
        & (edge_list["year"] == year)
    ].copy()

    if year_edges.empty:
        continue

    year_graph = nx.from_pandas_edgelist(
        year_edges,
        source="source",
        target="target",
        edge_attr=["weight", "source_iso3", "target_iso3"],
        create_using=nx.DiGraph(),
    )

    year_node_lookup = pd.concat(
        [
            year_edges[["source", "source_iso3"]].rename(
                columns={"source": "country", "source_iso3": "country_code"}
            ),
            year_edges[["target", "target_iso3"]].rename(
                columns={"target": "country", "target_iso3": "country_code"}
            ),
        ],
        ignore_index=True,
    ).drop_duplicates(subset=["country"])

    year_node_attr = year_node_lookup.set_index("country").to_dict("index")
    nx.set_node_attributes(year_graph, year_node_attr)

    year_node_data = pd.DataFrame.from_dict(dict(year_graph.nodes(data=True)), orient="index")
    year_node_data = year_node_data.reset_index().rename(
        columns={"index": "node", "country_code": "Area Code"}
    )

    year_node_data["weighted_out_degree"] = year_node_data["node"].map(dict(year_graph.out_degree(weight="weight")))
    year_node_data["weighted_in_degree"] = year_node_data["node"].map(dict(year_graph.in_degree(weight="weight")))

    year_merged_node = pd.merge(
        year_node_data,
        gdf,
        left_on=["Area Code"],
        right_on=["Area_Cd"],
        how="inner",
    )

    year_edge_data = pd.DataFrame([
        {"source": u, "target": v, **data}
        for u, v, data in year_graph.edges(data=True)
    ])

    year_merged_edge = pd.merge(
        year_edge_data,
        gdf,
        left_on=["source_iso3"],
        right_on=["Area_Cd"],
        how="inner",
    )
    year_merged_edge = year_merged_edge.drop(columns=["Area", "Area_Cd"])
    year_merged_edge = year_merged_edge.rename(columns={"lon": "start_lon", "lat": "start_lat"})

    year_merged_edge = pd.merge(
        year_merged_edge,
        gdf,
        left_on=["target_iso3"],
        right_on=["Area_Cd"],
        how="inner",
    )
    year_merged_edge = year_merged_edge.drop(columns=["Area", "Area_Cd"])
    year_merged_edge = year_merged_edge.rename(columns={"lon": "end_lon", "lat": "end_lat"})

    if year_merged_node.empty or year_merged_edge.empty:
        continue

    year_threshold = year_merged_edge["weight"].quantile(0.95)
    year_merged_edge_s = year_merged_edge[year_merged_edge["weight"] >= year_threshold].reset_index(drop=True)

    node_size_series = year_merged_node["weighted_out_degree"].fillna(0)
    max_node_size = node_size_series.max()

    if max_node_size <= 0:
        sizeref = 1
    else:
        sizeref = 2.0 * max_node_size / (35.0 ** 2)

    frame_traces = [
        go.Scattergeo(
            lon=year_merged_node["lon"],
            lat=year_merged_node["lat"],
            hoverinfo="text",
            text=(
                year_merged_node["node"]
                + "<br>Export: "
                + year_merged_node["weighted_out_degree"].fillna(0).round(1).astype(str)
                + "<br>Import: "
                + year_merged_node["weighted_in_degree"].fillna(0).round(1).astype(str)
            ),
            mode="markers",
            marker=dict(
                size=node_size_series,
                sizemode="area",
                sizeref=sizeref,
                sizemin=3,
                color="rgb(220, 53, 69)",
                line=dict(width=0.8, color="rgba(68, 68, 68, 0.25)"),
            ),
            showlegend=False,
        )
    ]

    max_value = year_merged_edge_s["weight"].max()

    for _, row in year_merged_edge_s.iterrows():
        if max_value <= 0:
            line_width = 0.8
        else:
            line_width = 0.8 + 3.5 * (row["weight"] / max_value)

        frame_traces.append(
            go.Scattergeo(
                lon=[row["start_lon"], row["end_lon"]],
                lat=[row["start_lat"], row["end_lat"]],
                mode="lines",
                line=dict(width=line_width, color="rgba(200, 30, 30, 0.75)"),
                opacity=0.55,
                hoverinfo="text",
                text=f"{row['source']} → {row['target']}<br>Value: {row['weight']:,.1f}",
                showlegend=False,
            )
        )

    animated_frames.append(go.Frame(data=frame_traces, name=str(year)))

if not animated_frames:
    raise ValueError(f"No animation frames could be built for item group: {animated_item_group}")

animated_fig = go.Figure(frames=animated_frames)
animated_fig.add_traces(animated_frames[0].data)

animated_fig.update_layout(
    title_text=f"Animated Global {animated_item_group.title()} Trade Value Network by Year",
    showlegend=False,
    geo=dict(
        scope="world",
        projection_type="equirectangular",
        showland=True,
        landcolor="rgb(243, 243, 243)",
        countrycolor="rgb(204, 204, 204)",
        showcountries=True,
    ),
    margin=dict(l=20, r=20, t=80, b=20),
    updatemenus=[
        dict(
            type="buttons",
            showactive=False,
            x=0.02,
            y=1.06,
            buttons=[
                dict(
                    label="Play",
                    method="animate",
                    args=[None, {"frame": {"duration": 900, "redraw": True}, "transition": {"duration": 300}, "fromcurrent": True}],
                ),
                dict(
                    label="Pause",
                    method="animate",
                    args=[[None], {"frame": {"duration": 0, "redraw": False}, "mode": "immediate", "transition": {"duration": 0}}],
                ),
            ],
        )
    ],
    sliders=[
        dict(
            active=0,
            currentvalue={"prefix": "Year: "},
            pad={"t": 40},
            steps=[
                dict(
                    label=frame.name,
                    method="animate",
                    args=[[frame.name], {"frame": {"duration": 0, "redraw": True}, "mode": "immediate", "transition": {"duration": 0}}],
                )
                for frame in animated_frames
            ],
        )
    ],
)

animated_html_path = f"outputs/{animated_item_group}_trade_flow_map_animated.html"
animated_fig.write_html(animated_html_path)
print(f"Saved animated interactive map to: {animated_html_path}")

try:
    display(IFrame(src=animated_html_path, width="100%", height=700))
except Exception as e:
    print("Inline display not available in this environment.")
    print(f"Open the HTML file manually: {animated_html_path}")
    print("Display error:", e)


# ### Subset the link based on the value

# In[ ]:


map_threshold = merged_edge['weight'].quantile(0.90)
merged_edge_s = merged_edge[merged_edge['weight'] >= map_threshold].reset_index(drop=True)
merged_edge_s


# In[ ]:


import os
import plotly.graph_objects as go
from IPython.display import IFrame, display

os.makedirs("outputs", exist_ok=True)

fig = go.Figure()

node_size_series = merged_node["weighted_out_degree"].fillna(0)
max_node_size = node_size_series.max()

if max_node_size <= 0:
    sizeref = 1
else:
    sizeref = 2.0 * max_node_size / (40.0 ** 2)

fig.add_trace(go.Scattergeo(
    lon=merged_node["lon"],
    lat=merged_node["lat"],
    hoverinfo="text",
    text=merged_node["node"],
    mode="markers",
    marker=dict(
        size=node_size_series,
        sizemode="area",
        sizeref=sizeref,
        sizemin=3,
        color="rgb(255, 0, 0)",
        line=dict(
            width=1,
            color="rgba(68, 68, 68, 0.2)"
        )
    )
))

max_value = merged_edge_s["weight"].max()

for _, row in merged_edge_s.iterrows():
    value = row["weight"]

    if max_value <= 0:
        line_width = 0.5
    else:
        line_width = 0.5 + 4 * (value / max_value)

    fig.add_trace(go.Scattergeo(
        lon=[row["start_lon"], row["end_lon"]],
        lat=[row["start_lat"], row["end_lat"]],
        mode="lines",
        line=dict(width=line_width, color="red"),
        opacity=0.6,
        hoverinfo="skip"
    ))

top5_exporters = (
    merged_node[["node", "weighted_out_degree"]]
    .sort_values("weighted_out_degree", ascending=False)
    .head(5)
    .reset_index(drop=True)
)

top5_importers = (
    merged_node[["node", "weighted_in_degree"]]
    .sort_values("weighted_in_degree", ascending=False)
    .head(5)
    .reset_index(drop=True)
)

top5_links = (
    merged_edge_s[["source", "target", "weight"]]
    .sort_values("weight", ascending=False)
    .head(5)
    .reset_index(drop=True)
)

exporter_text = "<b>Top 5 Exporters</b><br>"
for i, row in top5_exporters.iterrows():
    exporter_text += f"{i+1}. {row['node']}: {row['weighted_out_degree']:,.1f}<br>"

importer_text = "<b>Top 5 Importers</b><br>"
for i, row in top5_importers.iterrows():
    importer_text += f"{i+1}. {row['node']}: {row['weighted_in_degree']:,.1f}<br>"

link_text = "<b>Top 5 Links</b><br>"
for i, row in top5_links.iterrows():
    link_text += f"{i+1}. {row['source']} → {row['target']}: {row['weight']:,.1f}<br>"

fig.update_layout(
    title_text=f"{selected_year} Global {selected_item_group.title()} trade value network<br>(Hover for country names)",
    showlegend=False,
    geo=dict(
        scope="world",
        projection_type="equirectangular",
        showland=True,
        landcolor="rgb(243, 243, 243)",
        countrycolor="rgb(204, 204, 204)",
        showcountries=True
    ),
    margin=dict(l=20, r=360, t=80, b=20),
    annotations=[
        dict(
            x=1.02,
            y=0.88,
            xref="paper",
            yref="paper",
            text=exporter_text,
            showarrow=False,
            align="left",
            xanchor="left",
            yanchor="top",
            bordercolor="rgba(0,0,0,0.35)",
            borderwidth=1,
            borderpad=8,
            bgcolor="rgba(255,255,255,0.9)",
            font=dict(size=11, color="black")
        ),
        dict(
            x=1.02,
            y=0.60,
            xref="paper",
            yref="paper",
            text=importer_text,
            showarrow=False,
            align="left",
            xanchor="left",
            yanchor="top",
            bordercolor="rgba(0,0,0,0.35)",
            borderwidth=1,
            borderpad=8,
            bgcolor="rgba(255,255,255,0.9)",
            font=dict(size=11, color="black")
        ),
        dict(
            x=1.02,
            y=0.32,
            xref="paper",
            yref="paper",
            text=link_text,
            showarrow=False,
            align="left",
            xanchor="left",
            yanchor="top",
            bordercolor="rgba(0,0,0,0.35)",
            borderwidth=1,
            borderpad=8,
            bgcolor="rgba(255,255,255,0.9)",
            font=dict(size=11, color="black")
        )
    ]
)

html_path = f"outputs/{selected_item_group}_{selected_year}_trade_flow_map.html"
fig.write_html(html_path)
print(f"Saved interactive map to: {html_path}")

try:
    display(IFrame(src=html_path, width="100%", height=700))
except Exception as e:
    print("Inline display not available in this environment.")
    print(f"Open the HTML file manually: {html_path}")
    print("Display error:", e)

