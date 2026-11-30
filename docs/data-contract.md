# Data Contract (M0)

## Catalog CSV

UTF-8 CSV with header and one item per row:

| Field | Required | Allowed values / meaning |
|---|---:|---|
| `item_id` | Yes | Unique stable string |
| `category` | Yes | `top` or `bottom` |
| `display_name` | Yes | Human-readable name |
| `color` | No | `black`, `white`, `navy`, `blue`, `beige`, `brown`, `green`, `red`, `pink`, `yellow`, `purple`, `multicolor` |
| `pattern` | No | `solid`, `stripe`, `plaid`, `floral`, `graphic`, `denim_wash` |
| `formality` | No | `casual`, `smart_casual`, `formal` |
| `image_path` | No | Optional local display asset path; not a scoring input |

Empty optional CSV cells mean unavailable metadata. M0 sample products and attributes are synthetic.

## Pair labels CSV

UTF-8 CSV with header: `top_id,bottom_id,judgment`. Judgment is an integer: `0` = doesn't work, `1` = acceptable, `2` = works well. Each pair must reference one top and one bottom in the catalog; pair keys must be unique.

## Evaluation split JSON

Object with `strategy` set to `group_by_top`, and arrays `tuning_top_ids` and `holdout_top_ids`. The arrays must be disjoint, and every labeled top must appear in exactly one partition. Holdout labels are only for final evaluation.

## Scoring config JSON

`weights` maps `color`, `pattern`, and `formality` to non-negative numbers. `compatibility_scale` documents the feature output range `[0, 1]`; exact pair lookup values are defined in the scoring milestone.
