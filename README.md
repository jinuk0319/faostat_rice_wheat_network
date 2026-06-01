# FAOSTAT Rice and Wheat Trade Network Analysis

## Overview

This project analyzes global rice and wheat trade as directed, weighted networks using FAOSTAT trade data. Countries are represented as nodes, export flows are represented as weighted edges, and the analysis compares how rice and wheat trade networks change across years.

The main analysis is in `faostat_rice_wheat_network.ipynb`.

If GitHub has trouble rendering the notebook preview, the same notebook code is also available as a plain Python script in `faostat_rice_wheat_network.py`.

## Research Question

How do global rice and wheat trade networks differ in structure, connectivity, centrality, and geographic flow patterns over time?

## Dataset

The project uses FAOSTAT detailed trade matrix data. The raw FAOSTAT CSV files are not included in this repository because they are large source data files. The notebook is designed to read the raw trade matrix locally, filter for export value, and construct network-ready edge lists.

Generated data files such as CSV edge lists and downloaded geographic zip files are also excluded from Git. The repository includes only selected visual outputs for portfolio review.

## Methods

- Clean and filter FAOSTAT trade records for rice and wheat export values
- Build directed weighted trade networks by year and commodity
- Construct country-level node and edge tables
- Compute global network metrics such as density, node counts, and total trade value
- Compute local metrics such as in-degree, out-degree, weighted degree, and betweenness centrality
- Compare rice and wheat network trends over time
- Visualize high-centrality trade networks with NetworkX
- Create static and interactive geographic trade-flow maps with GeoPandas and Plotly

## Tools and Libraries

- Python
- Jupyter Notebook
- pandas and NumPy
- NetworkX
- Matplotlib
- Plotly
- GeoPandas
- powerlaw

## Key Outputs

The `outputs/` folder contains selected figures and interactive maps generated from the notebook.

### Trend Figures

![Rice vs wheat total trade amount by year](outputs/rice_vs_wheat_total_trade_amount_by_year.png)

![Rice vs wheat network density by year](outputs/rice_vs_wheat_network_density_by_year.png)

![Rice vs wheat number of nodes by year](outputs/rice_vs_wheat_number_of_nodes_by_year.png)

### Network Figures

![2014 wheat betweenness network top 15](outputs/wheat_2014_betweenness_network_top15.png)

![Top 10 betweenness centrality](outputs/top10_betweenness_centrality_wheat_2014.png)

### Degree Distribution

![2014 wheat degree distribution log-log](outputs/wheat_2014_degree_distribution_loglog.png)

![2014 wheat power law fit](outputs/wheat_2014_power_law_fit.png)

## Interactive Maps

The repository includes interactive HTML maps in `outputs/`:

- `outputs/rice_2024_trade_flow_map.html`
- `outputs/wheat_2014_trade_flow_map.html`
- `outputs/wheat_2024_trade_flow_map.html`
- `outputs/wheat_trade_flow_map_animated.html`
- `outputs/selected_trade_flow_map.html`

GitHub does not render local HTML interactively in the README, but the files can be downloaded and opened in a browser.

## What I Learned

This project helped me practice turning international trade records into graph data, comparing network structures across commodities and years, and connecting centrality metrics with geographic trade-flow visualization.

## Relevance

The project demonstrates graph intelligence skills using real-world economic network data: graph construction, weighted directed networks, centrality analysis, temporal comparison, and spatial visualization. These methods are relevant to research on supply chains, food systems, economic networks, and global dependency structures.
