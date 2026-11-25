"""Build Retail fact lineage from the join and measure configuration actually run."""
from dataclasses import replace

from src.metadata.dictionary import ColumnMetadata, DataDictionary, LineageStep


def fact_dictionary(fact, dictionaries: dict[str, DataDictionary], config: dict) -> DataDictionary:
    origins = {column.standardized_name: column for column in dictionaries[config["fact"]].columns}
    fact_name = "analytical_fact"
    for join in config.get("joins", []):
        table = join["table"]
        parent = {c.standardized_name: c for c in dictionaries[table].columns}
        for field in join["fields"]:
            column = parent[field]
            inputs = tuple(dict.fromkeys((
                f"{table}.{field}",
                *(f"{origins[key].dataset_name}.{key}" for key in join["keys"]),
                *(f"{table}.{key}" for key in join["keys"]))))
            origins[field] = replace(column, lineage=(*column.lineage,
                LineageStep("join_dimensions", inputs, "Validated many-to-one lookup.", str(fact[field].dtype))))
    for canonical, source in config["fields"].items():
        if canonical in fact and source in origins and canonical != source:
            origins[canonical] = replace(origins[source], lineage=(*origins[source].lineage,
                LineageStep("transform_fact", (f"{fact_name}.{source}",), f"Map to {canonical}.",
                            str(fact[canonical].dtype))))
    definitions = {
        "revenue": (("quantity", "unit_price", "discount"), "Quantity × unit price × (1 − discount)."),
        "cost": (("quantity", "unit_cost"), "Quantity × unit cost."),
        "gross_profit": (("revenue", "cost"), "Revenue minus cost."),
        "month": (("order_date",), "Extract calendar month."),
        "year": (("order_date",), "Extract calendar year."),
    }
    result = []
    for index, name in enumerate(fact, 1):
        dtype = "decimal" if name in {"revenue", "cost", "gross_profit"} else str(fact[name].dtype)
        if name in origins and name not in definitions:
            original = origins[name]
            # Counts from the input table are not counts after joins and quarantine.
            result.append(replace(original, dataset_name=fact_name, standardized_name=name, position=index,
                                  processed_type=dtype, nullable=None, null_count=None, null_percentage=None,
                                  unique_count=None, duplicate_value_count=None, minimum=None, maximum=None,
                                  possible_primary_key=False, key_status="unconfirmed", warnings=()))
            continue
        lineage = ()
        if name in definitions:
            inputs, logic = definitions[name]
            if all(input_name in fact for input_name in inputs):
                lineage = (LineageStep("transform_fact", tuple(f"{fact_name}.{key}" for key in inputs), logic, dtype),)
        elif name == "currency" and "currency" in config:
            lineage = (LineageStep("configured_currency", ("analytics.currency",),
                                   f"Use declared transaction currency {config['currency']}.", dtype),)
        result.append(ColumnMetadata(fact_name, None, name, index, None, None, dtype, None, None,
                                     None, None, None, None, None, None, lineage=lineage))
    source = dictionaries[config["fact"]]
    return DataDictionary(source.dataset_id + "-fact", fact_name, None, "derived", None, "pipeline",
                          len(fact), None, None, source.fingerprint, tuple(result))
