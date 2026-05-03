# Demo-to-Project Adaptation Plan

This document maps the professor demo notebook [CSI500_module2_Park.ipynb](/home/jinuk/workspace/GMU/CSI%20500/Social%20Network%20Analysis/CSI500_module2_Park.ipynb) into the planned project notebook for FAOSTAT rice vs wheat trade analysis.

The goal is to follow the professor demo as closely as possible in workflow, section order, and visualization style, while adapting it for:

- a much larger FAOSTAT CSV
- two item groups: rice and wheat
- all available years instead of one year
- memory-safe chunked processing

This is a mapping document only. It is not the final notebook code.

## Section 1: Imports and Setup

### Demo section / cell

Professor demo cells `1-2` import the main libraries:

- `pandas`
- `networkx`
- `matplotlib`
- `Counter`
- `numpy`
- `itemgetter`
- `powerlaw`

It also sets `pd.set_option('display.max_columns', None)`.

### My project equivalent

Use the same import style and purpose in the project notebook:

- `pandas` for chunked CSV processing and result tables
- `networkx` for graph creation
- `matplotlib` and `powerlaw` for degree distribution analysis
- `plotly.graph_objects` for the world flow map
- `geopandas` for centroid-based coordinates

The only functional adaptation is that `pandas.read_csv(...)` should later use `chunksize=...` during preprocessing because the FAOSTAT trade file is too large to load safely at once.

### What stays the same

- Same notebook opening structure
- Same analysis libraries
- Same overall teaching style: import first, then work step by step

### What must change

- Add chunked reading during preprocessing
- Keep only columns that are truly needed for trade edges and outputs

## Section 2: Data Prep - Load Trade Data

### Demo section / cell

Professor demo cells `3-6` begin the data prep section and load one trade CSV directly:

```python
link = pd.read_csv("Trade_DetailedTradeMatrix_E_All_Data_(Normalized).csv", encoding='ISO-8859-1')
```

### My project equivalent

This section should still be the start of the notebook's real workflow, but the loading method must change because the FAOSTAT file is large.

The project version should:

1. Read the FAOSTAT trade CSV in chunks.
2. In each chunk, keep only rows relevant to:
   - `Export quantity`
   - rice-related items
   - wheat-related items
   - valid reporter/partner countries
   - positive values
3. Keep only the minimum columns needed for the edge list.
4. Append filtered chunk results into a list.
5. Concatenate the filtered chunks into one cleaned trade dataframe after preprocessing is complete.

### What stays the same

- This is still the notebook's first real data step.
- The goal is still to create a trade-link dataframe that will later become the network edge list.

### What must change

- Full-file loading becomes chunked loading.
- Filtering happens during loading, not after loading the entire file.
- Unnecessary columns should be removed as early as possible.

## Section 3: Create an Edge List

### Demo section / cell

Professor demo cells `7-10` define the edge-list idea and then reduce the raw trade file to these columns:

- reporter country code
- reporter country name
- partner country code
- partner country name
- item
- element
- year
- unit
- value

Then the demo filters to:

- one item: `Avocados`
- one element: `Export quantity`
- one year: `2023`
- positive trade volume

### My project equivalent

This section should produce the project's cleaned edge-list dataframe, still in the same spirit as the demo.

The project edge-list should contain the equivalent fields:

- origin country code
- destination country code
- origin country name
- destination country name
- year
- item group
- weight/value

Because the raw FAOSTAT item names may be more specific than just `rice` or `wheat`, this step should also include an item-group standardization rule, for example:

- map selected rice item names to `rice`
- map selected wheat item names to `wheat`

That gives us one cleaned edge-list table that covers all years and both item groups.

### What stays the same

- The edge list is still the central table used to build the network.
- We still reduce the raw dataset to the columns needed for network analysis.
- We still filter to export quantity and positive trade values.

### What must change

- `Avocados` becomes `rice` and `wheat`.
- One-year filtering is removed from preprocessing.
- The cleaned edge list should keep all years, because later analysis will loop through years.
- Large-file-safe filtering must happen while reading chunks.

## Section 4: Node Data from Additional Sources

### Demo section / cell

Professor demo cells `11-17` build a node table from separate datasets, then merge the variables into one node dataframe and attach those attributes to the graph.

The demo uses external node attributes such as:

- agricultural land
- GDP per capita

### My project equivalent

For this project, the most practical and still demo-faithful choice is:

- skip external node attributes for now
- construct node tables directly from the trade network plus geographic centroids later

This is the best choice because the core assignment is trade-network analysis across all years for rice and wheat, and the major added complexity already comes from chunked processing and multi-year looping.

A project node table can still exist, but its role should be simpler:

- derive the list of active countries from the graph or cleaned edge list
- later merge that country list with geographic centroid data for visualization

### What stays the same

- There is still a distinct "node data" concept in the workflow.
- Nodes still receive attributes before or during visualization.
- The notebook still separates edge preparation from node preparation.

### What must change

- External socioeconomic node datasets are skipped for now.
- The project node table should be built from:
  - countries appearing in the trade network
  - country codes/names already present in the trade data
  - centroid coordinates from the world geometry file

## Section 5: Build the Directed Graph

### Demo section / cell

Professor demo cell `19` creates a directed NetworkX graph from the filtered edge list:

- source = reporter country name
- target = partner country name
- edge attribute = `Value`

Then it attaches node attributes.

### My project equivalent

This exact graph-building idea should be preserved.

For the project, inside the year-and-item loop, build `g` from the subset of the cleaned edge list for one item group and one year.

At that point:

- source should be exporter country
- target should be importer country
- edge weight should be trade quantity/value

If the project keeps country code and country name together, it is usually safer to build the graph with country names only if that matches the professor demo's style, but keep the corresponding country codes in the subset dataframe so they can be used later for merging with map coordinates.

### What stays the same

- Directed graph
- One graph built from one filtered trade subset
- Edge weight stored as trade amount

### What must change

- Graph creation moves inside a nested loop over item group and year.
- Each graph is year-specific and item-specific instead of being a single 2023 avocado graph.

## Section 6: Inspect Nodes and Edges

### Demo section / cell

Professor demo cells `20-21` inspect:

- `g.nodes(data=True)`
- `g.edges(data=True)`

### My project equivalent

The notebook should keep a light inspection step for one sample subset, mainly for validation.

This should not become a huge repeated output across all years. Instead, it should be used sparingly:

- inspect one selected year/item example after preprocessing
- confirm node names, edges, and weights look correct

### What stays the same

- Same purpose: sanity-check the graph structure.

### What must change

- Avoid printing large graph structures for every loop iteration.
- Use this as a spot-check, not a repeated reporting step.

## Section 7: Global Network Analysis

### Demo section / cell

Professor demo cells `18` and `22` introduce the analysis section and compute network density.

### My project equivalent

This section should become the project's global-results block inside the loop.

For each item group and each year:

- subset the cleaned edge list
- build `g`
- compute:
  - `density`
  - number of nodes
  - number of edges
  - total trade amount

Then append one dictionary or row to the global results list.

### What stays the same

- Density remains one of the first network-level metrics.
- Global metrics are computed after the graph is built.

### What must change

- Add `n_nodes`, `n_edges`, and `total_amount`.
- Store results across all years instead of printing only one value.

## Section 8: Degree Distribution and Power-Law Analysis

### Demo section / cell

Professor demo cells `23-27`:

- compute degree counts
- plot the degree distribution on log-log axes
- fit a power-law distribution
- compare power-law vs exponential

### My project equivalent

This section should remain in the notebook, but it should be treated as a focused analysis view rather than something repeated for every year automatically.

Practical adaptation:

- keep the same degree-distribution logic
- apply it to one selected item and one selected year when needed
- use it as a demonstration figure or deeper analysis cell

This is more faithful to the professor demo than trying to mass-produce a power-law figure for every year.

### What stays the same

- Same type of degree analysis
- Same visual style with log-log plotting
- Same optional power-law fit workflow

### What must change

- Do not run power-law fitting for every year by default unless there is a clear need.
- Use selected subsets for detailed figures.

## Section 9: In-Degree and Out-Degree Metrics

### Demo section / cell

Professor demo cells `28-32` compute weighted out-degree and weighted in-degree, assign them as node attributes, and sort the results.

### My project equivalent

This section should directly support the local-results table in the project.

For each item group and year:

- compute:
  - unweighted in-degree
  - unweighted out-degree
  - weighted in-degree
  - weighted out-degree
- append one row per country to the local results list

Each local row should include at least:

- item group
- year
- country
- country code if available
- in-degree
- out-degree
- weighted in-degree
- weighted out-degree

### What stays the same

- Same network idea: compare incoming and outgoing connectivity/volume.
- Degree-based node measures remain central.

### What must change

- Results should be stored in a dataframe-friendly list instead of only being displayed interactively.
- Use both weighted and unweighted degree values in the local output.

## Section 10: Plotly Flow-Map Example

### Demo section / cell

Professor demo cells `33-35` show a Plotly example using airports and flight paths before adapting the same structure to the trade network.

### My project equivalent

This section should still exist in spirit, but it can be shortened.

The important lesson from the demo is not the airport data itself. The important lesson is the visual grammar:

- node markers at longitude/latitude
- line segments between origin and destination
- line width or opacity tied to flow amount

The project notebook should keep that exact flow-map logic for the final network visualization.

### What stays the same

- Plotly `Scattergeo` approach
- markers for nodes and lines for flows
- emphasis on geographic trade flows

### What must change

- No need to rely on the airport example as part of the core project workflow unless included briefly for context.
- The real map should use only project trade data.

## Section 11: Geographic Data Preparation

### Demo section / cell

Professor demo cells `36-49` adapt the Plotly flow map to the trade data by:

1. reading a world shapefile
2. computing centroids
3. preparing node data
4. converting graph edges to a dataframe
5. merging source coordinates
6. merging target coordinates

### My project equivalent

This section should be reproduced very closely.

For the selected item/year subset used for visualization:

1. prepare the node dataframe from the graph
2. read the world country geometry file
3. compute centroids
4. merge node coordinates using country code or country name
5. convert graph edges into an edge dataframe
6. merge source coordinates
7. merge target coordinates

This is the most direct demo-to-project match in the notebook.

### What stays the same

- Same section order
- Same centroid-based world map preparation
- Same node dataframe and edge dataframe workflow

### What must change

- Use a reliable merge key for FAOSTAT country identifiers.
- Keep only columns necessary for mapping after each merge.
- If country names differ between FAOSTAT and geometry data, country code matching should be preferred where possible.

## Section 12: Visualization Subset Rule

### Demo section / cell

Professor demo cells `50-53` subset the edges by value threshold and then draw one world trade map for one selected case.

### My project equivalent

This rule should be explicit in the project notebook:

- preprocessing uses all years
- result tables use all years
- visualization uses only one selected item and one selected year at a time

The world flow map should be built only from that selected subset.

This selected subset should then go through the same map-building flow as the demo:

- selected item
- selected year
- build graph
- create node and edge map tables
- apply a value threshold for visual clarity
- draw the world map in Plotly

### What stays the same

- One map per chosen case
- Same visual style as the professor demo
- Same logic of thresholding heavy flows before drawing lines

### What must change

- Do not attempt to visualize all years at once on one map.
- The user should choose one item group and one year for the map.

## For-Loop Design for All Years

This is the loop structure the project notebook should use for analysis output.

### Practical coding design

1. Start with the fully cleaned edge-list dataframe that already contains:
   - all years
   - both item groups
   - only needed columns
   - only valid positive export-quantity rows

2. Create two empty Python lists:
   - `global_results = []`
   - `local_results = []`

3. Define the item groups to iterate over:
   - `rice`
   - `wheat`

4. Define the sorted list of years from the cleaned edge-list dataframe.

5. Use a nested loop:

```python
for item_group in ['rice', 'wheat']:
    for year in sorted_years:
        subset = edge_list[(edge_list['item_group'] == item_group) & (edge_list['year'] == year)].copy()
```

6. Inside the loop:

- skip the iteration if `subset` is empty
- build directed graph `g`
- compute:
  - `density`
  - `n_nodes`
  - `n_edges`
  - `total_amount`
- append one row to `global_results`

7. Then compute node-level measures:

- `in_degree`
- `out_degree`
- `weighted_in_degree`
- `weighted_out_degree`

8. For each country in the graph:

- create one dictionary containing:
  - item group
  - year
  - country
  - country code if available
  - in-degree
  - out-degree
  - weighted in-degree
  - weighted out-degree
- append that dictionary to `local_results`

9. After the loops finish:

- convert `global_results` to a pandas dataframe
- convert `local_results` to a pandas dataframe

### Why this design matches the professor demo

The professor demo builds one graph from one filtered trade subset and computes metrics from that graph.

The project version should do the exact same thing repeatedly:

- one item group
- one year
- one graph
- one set of global metrics
- one set of local node metrics

So the loop is not a new architecture. It is simply the demo's single-case workflow repeated across all years and both item groups.

## Visualization Rule

This project should follow this clear division of labor:

- preprocessing: use all years
- global metrics output: use all years
- local metrics output: use all years
- world map visualization: use one selected item and one selected year only

That means:

1. The chunked preprocessing step prepares the full cleaned trade edge list for every year.
2. The nested loop generates global and local metrics for every year and both item groups.
3. The visualization cells later choose one subset only, such as:
   - rice in 2018
   - wheat in 2021
4. The world flow map is built from that selected subset only.
5. The plotting style should stay close to the professor demo:
   - Plotly `Scattergeo`
   - red node markers
   - red trade-flow lines
   - marker sizes tied to degree measure
   - line width tied to trade amount
   - world map scope and simple geographic styling

## Node-Data Adaptation Decision

The professor demo uses external node tables from other datasets.

For this project, the most faithful and practical choice is:

- skip external node attributes for now
- construct node tables directly from the trade network plus geographic centroids

### Why this is the right choice

- It preserves the demo's separation between edge preparation and node preparation.
- It supports the same final map workflow.
- It avoids adding a second large data-integration problem before the core rice-vs-wheat network analysis is working.
- It keeps the notebook focused on the assignment's main trade-network task.

### How the project node table should work

For a selected item/year subset:

1. derive nodes from the graph or edge list
2. retain country names and country codes
3. merge with world centroid data
4. use the merged node table for plotting node markers

This keeps the notebook close to the professor demo without forcing unnecessary external node variables into the first implementation.

## Final Implementation Principle

The final notebook should be written as a faithful adaptation of the professor demo, not as a redesign.

The main substitutions are:

- avocado -> rice and wheat
- one year -> all years through a nested loop
- direct full-file load -> chunked preprocessing
- one final graph visualization -> one selected item/year visualization

Everything else should stay as close as possible to the professor's structure, sequence, and visual style.
