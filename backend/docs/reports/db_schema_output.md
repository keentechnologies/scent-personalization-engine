# Database Schema & Relationships

## Entity-Relationship Diagram

```mermaid
erDiagram
    addresses {
        uuid id PK
        varchar consignee_name
        varchar phone_number
        varchar secondary_phone_number
        varchar address_type
        varchar address_line_1
        varchar address_line_2
        varchar city
        varchar state
        varchar pincode
        bool deleted
        timestamp created_at
        timestamp updated_at
    }

    users {
        uuid id PK
        varchar phone_number
        bool is_verified
        timestamp created_at
        timestamp updated_at
    }

    climate_score_table {
        uuid id PK
        uuid session_id FK
        varchar climate_code
        timestamp created_at
        timestamp updated_at
    }

    gender_score_table {
        uuid id PK
        uuid session_id FK
        FLOAT masculine_score
        FLOAT feminine_score
        FLOAT unisex_score
        timestamp created_at
        timestamp updated_at
    }

    personality_score_table {
        uuid id PK
        uuid session_id FK
        int pr_1
        int pr_2
        int pr_3
        int pr_4
        int pr_5
        timestamp created_at
        timestamp updated_at
    }

    master_sensitivity_table {
        int id PK
        varchar key
        varchar name
        TEXT description
        timestamp created_at
        timestamp updated_at
    }

    master_personality_accord_mapping {
        int id PK
        varchar personality_key FK
        varchar accord_key FK
        timestamp created_at
        timestamp updated_at
    }

    cart_activity_traces {
        uuid id PK
        uuid user_id
        uuid session_id
        uuid pre_cart_item_id FK
        varchar combo_name
        varchar action_type
        varchar size
        int old_qty
        int new_qty
        timestamp created_at
    }

    pincode_zoneid_mapping_table {
        int id PK
        varchar pincode
        DOUBLE latitude
        DOUBLE longitude
        varchar zone_id FK
        timestamp created_at
        timestamp updated_at
    }

    master_zone_table {
        int id PK
        varchar zone_id
        varchar zone_name
        DOUBLE latitude
        DOUBLE longitude
        timestamp created_at
        timestamp updated_at
    }

    occasion_table_history {
        uuid id PK
        uuid session_id FK
        bool oc_1
        bool oc_2
        bool oc_3
        bool oc_4
        bool oc_5
        bool oc_6
        bool oc_7
        bool oc_8
        bool oc_9
        bool oc_10
        bool oc_11
        bool oc_12
        bool oc_13
        bool oc_14
        bool oc_15
        bool oc_16
        bool oc_17
        bool oc_18
        bool oc_19
        bool oc_20
        bool oc_21
        bool oc_22
        bool oc_23
        bool oc_24
        bool oc_25
        bool oc_26
        bool oc_27
        bool oc_28
        bool oc_29
        bool oc_30
        bool oc_31
        bool oc_32
        bool oc_33
        bool oc_34
        bool oc_35
        bool oc_36
        bool oc_37
        bool oc_38
        bool oc_39
        bool oc_40
        bool oc_41
        bool oc_42
        bool oc_43
        bool oc_44
        timestamp created_at
    }

    orders {
        uuid id PK
        uuid user_id FK
        uuid session_id FK
        uuid address_id FK
        numeric total_amount
        numeric delivery_charge
        numeric payable_amount
        varchar status
        varchar razorpay_order_id
        varchar razorpay_payment_id
        varchar razorpay_signature
        timestamp created_at
        timestamp updated_at
    }

    perception_score_table_history {
        uuid id PK
        uuid session_id FK
        bool p_1
        bool p_2
        bool p_3
        bool p_4
        bool p_5
        bool p_6
        bool p_7
        bool p_8
        bool p_9
        bool p_10
        bool p_11
        bool p_12
        bool p_13
        bool p_14
        bool p_15
        bool p_16
        bool p_17
        bool p_18
        bool p_19
        bool p_20
        bool p_21
        bool p_22
        timestamp created_at
    }

    master_accord_table {
        int id PK
        varchar key
        varchar name
        varchar note_type
        timestamp created_at
        timestamp updated_at
    }

    occasion_table {
        uuid id PK
        uuid session_id FK
        bool oc_1
        bool oc_2
        bool oc_3
        bool oc_4
        bool oc_5
        bool oc_6
        bool oc_7
        bool oc_8
        bool oc_9
        bool oc_10
        bool oc_11
        bool oc_12
        bool oc_13
        bool oc_14
        bool oc_15
        bool oc_16
        bool oc_17
        bool oc_18
        bool oc_19
        bool oc_20
        bool oc_21
        bool oc_22
        bool oc_23
        bool oc_24
        bool oc_25
        bool oc_26
        bool oc_27
        bool oc_28
        bool oc_29
        bool oc_30
        bool oc_31
        bool oc_32
        bool oc_33
        bool oc_34
        bool oc_35
        bool oc_36
        bool oc_37
        bool oc_38
        bool oc_39
        bool oc_40
        bool oc_41
        bool oc_42
        bool oc_43
        bool oc_44
        timestamp created_at
        timestamp updated_at
    }

    perception_score_table {
        uuid id PK
        uuid session_id FK
        bool p_1
        bool p_2
        bool p_3
        bool p_4
        bool p_5
        bool p_6
        bool p_7
        bool p_8
        bool p_9
        bool p_10
        bool p_11
        bool p_12
        bool p_13
        bool p_14
        bool p_15
        bool p_16
        bool p_17
        bool p_18
        bool p_19
        bool p_20
        bool p_21
        bool p_22
        timestamp created_at
        timestamp updated_at
    }

    price_configs {
        varchar size PK
        numeric price
        timestamp created_at
        timestamp updated_at
    }

    final_user_recommendation {
        uuid id PK
        uuid session_id FK
        TEXT recommendations
        timestamp created_at
        timestamp updated_at
    }

    master_climate_accord_mapping {
        int id PK
        varchar climate_key FK
        varchar accord_key FK
        int breach_count
        timestamp created_at
        timestamp updated_at
    }

    sensitivity_filters {
        uuid id PK
        uuid session_id FK
        bool has_migraine_issues
        bool has_respiratory_issues
        bool has_skin_sensitivity
        bool has_strong_smell_discomfort
        bool has_body_odour_concern
        timestamp created_at
        timestamp updated_at
    }

    user_addresses {
        uuid id PK
        uuid user_id FK
        uuid address_id FK
        bool is_default
        timestamp created_at
        timestamp updated_at
    }

    master_perception_table {
        int id PK
        varchar key
        varchar name
        TEXT description
        timestamp created_at
        timestamp updated_at
    }

    personality_score_table_history {
        uuid id PK
        uuid session_id FK
        int pr_1
        int pr_2
        int pr_3
        int pr_4
        int pr_5
        timestamp created_at
    }

    pincode_city_state_mapping_table {
        int id PK
        varchar pincode
        varchar city
        varchar state
        timestamp created_at
        timestamp updated_at
    }

    user_accord_score_table {
        uuid id PK
        uuid session_id FK
        JSONB accord_scores
        timestamp created_at
        timestamp updated_at
    }

    sensitivity_filter_history {
        uuid id PK
        uuid session_id FK
        bool has_migraine_issues
        bool has_respiratory_issues
        bool has_skin_sensitivity
        bool has_strong_smell_discomfort
        bool has_body_odour_concern
        timestamp created_at
    }

    master_perception_accord_mapping {
        int id PK
        varchar perception_key FK
        varchar accord_key FK
        varchar score_level
        FLOAT score_value
        timestamp created_at
        timestamp updated_at
    }

    user_sessions {
        uuid id PK
        uuid user_id FK
        varchar current_stage
        varchar pincode
        varchar status
        timestamp created_at
        timestamp updated_at
    }

    order_items {
        uuid id PK
        uuid order_id FK
        varchar size
        int qty
        numeric price
        varchar combo_name
        TEXT description
        varchar accord_1_id
        numeric accord_1_volume_ml
        varchar accord_2_id
        numeric accord_2_volume_ml
        varchar accord_3_id
        numeric accord_3_volume_ml
        timestamp created_at
    }

    pre_cart_items {
        uuid id PK
        uuid user_id FK
        uuid session_id FK
        SMALLINT recommendation_rank
        bool is_default_selected
        varchar accord_1_id
        numeric accord_1_volume_ml
        varchar accord_2_id
        numeric accord_2_volume_ml
        varchar accord_3_id
        numeric accord_3_volume_ml
        int quantity
        varchar combo_name
        TEXT description
        TEXT justification
        timestamp created_at
        timestamp updated_at
    }

    master_zone_climate_table {
        int id PK
        varchar zone_id FK
        int month_number
        DOUBLE avg_temperature
        DOUBLE avg_humidity
        DOUBLE avg_rainfall
        timestamp created_at
        timestamp updated_at
    }

    master_gender_table {
        int id PK
        varchar accord_key FK
        DOUBLE unisex_value
        DOUBLE female_value
        DOUBLE male_value
        timestamp created_at
        timestamp updated_at
    }

    master_climate_table {
        int id PK
        varchar key
        varchar name
        TEXT description
        timestamp created_at
        timestamp updated_at
    }

    master_personality_table {
        int id PK
        varchar key
        varchar name
        TEXT description
        timestamp created_at
        timestamp updated_at
    }

    cart_items {
        uuid id PK
        uuid pre_cart_item_id FK
        int qty
        varchar size FK
        timestamp created_at
        timestamp updated_at
    }

    gender_score_table_history {
        uuid id PK
        uuid session_id FK
        FLOAT masculine_score
        FLOAT feminine_score
        FLOAT unisex_score
        timestamp created_at
    }

    master_sensitivity_accord_mapping {
        int id PK
        varchar sensitivity_key FK
        varchar accord_key FK
        int is_flagged
        timestamp created_at
        timestamp updated_at
    }

    climate_score_table }|--|| user_sessions : "session_id -> id"
    gender_score_table }|--|| user_sessions : "session_id -> id"
    personality_score_table }|--|| user_sessions : "session_id -> id"
    master_personality_accord_mapping }|--|| master_personality_table : "personality_key -> key"
    master_personality_accord_mapping }|--|| master_accord_table : "accord_key -> key"
    cart_activity_traces }|--|| pre_cart_items : "pre_cart_item_id -> id"
    pincode_zoneid_mapping_table }|--|| master_zone_table : "zone_id -> zone_id"
    occasion_table_history }|--|| user_sessions : "session_id -> id"
    orders }|--|| users : "user_id -> id"
    orders }|--|| user_sessions : "session_id -> id"
    orders }|--|| addresses : "address_id -> id"
    perception_score_table_history }|--|| user_sessions : "session_id -> id"
    occasion_table }|--|| user_sessions : "session_id -> id"
    perception_score_table }|--|| user_sessions : "session_id -> id"
    final_user_recommendation }|--|| user_sessions : "session_id -> id"
    master_climate_accord_mapping }|--|| master_climate_table : "climate_key -> key"
    master_climate_accord_mapping }|--|| master_accord_table : "accord_key -> key"
    sensitivity_filters }|--|| user_sessions : "session_id -> id"
    user_addresses }|--|| users : "user_id -> id"
    user_addresses }|--|| addresses : "address_id -> id"
    personality_score_table_history }|--|| user_sessions : "session_id -> id"
    user_accord_score_table }|--|| user_sessions : "session_id -> id"
    sensitivity_filter_history }|--|| user_sessions : "session_id -> id"
    master_perception_accord_mapping }|--|| master_perception_table : "perception_key -> key"
    master_perception_accord_mapping }|--|| master_accord_table : "accord_key -> key"
    user_sessions }|--|| users : "user_id -> id"
    order_items }|--|| orders : "order_id -> id"
    pre_cart_items }|--|| users : "user_id -> id"
    pre_cart_items }|--|| user_sessions : "session_id -> id"
    master_zone_climate_table }|--|| master_zone_table : "zone_id -> zone_id"
    master_gender_table }|--|| master_accord_table : "accord_key -> key"
    cart_items }|--|| pre_cart_items : "pre_cart_item_id -> id"
    cart_items }|--|| price_configs : "size -> size"
    gender_score_table_history }|--|| user_sessions : "session_id -> id"
    master_sensitivity_accord_mapping }|--|| master_sensitivity_table : "sensitivity_key -> key"
    master_sensitivity_accord_mapping }|--|| master_accord_table : "accord_key -> key"
```

## Table Details

### `addresses`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `UUID` | `False` | `True` | No | Default: `<function uuid7 at 0xffff8f8520c0>` |
| `consignee_name` | `VARCHAR` | `False` | `False` | No | None |
| `phone_number` | `VARCHAR(15)` | `False` | `False` | No | None |
| `secondary_phone_number` | `VARCHAR(15)` | `True` | `False` | No | None |
| `address_type` | `VARCHAR` | `False` | `False` | No | Default: `home` |
| `address_line_1` | `VARCHAR` | `False` | `False` | No | None |
| `address_line_2` | `VARCHAR` | `True` | `False` | No | None |
| `city` | `VARCHAR` | `False` | `False` | No | None |
| `state` | `VARCHAR` | `False` | `False` | No | None |
| `pincode` | `VARCHAR(10)` | `False` | `False` | No | None |
| `deleted` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `cart_activity_traces`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `UUID` | `False` | `True` | No | Default: `<function uuid7 at 0xffff8f7132e0>` |
| `user_id` | `UUID` | `False` | `False` | No | None |
| `session_id` | `UUID` | `False` | `False` | No | None |
| `pre_cart_item_id` | `UUID` | `True` | `False` | `pre_cart_items.id` | None |
| `combo_name` | `VARCHAR` | `True` | `False` | No | None |
| `action_type` | `VARCHAR` | `False` | `False` | No | None |
| `size` | `VARCHAR` | `True` | `False` | No | None |
| `old_qty` | `INTEGER` | `True` | `False` | No | None |
| `new_qty` | `INTEGER` | `True` | `False` | No | None |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `cart_items`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `UUID` | `False` | `True` | No | Default: `<function uuid7 at 0xffff8f50a480>` |
| `pre_cart_item_id` | `UUID` | `False` | `False` | `pre_cart_items.id` | None |
| `qty` | `INTEGER` | `False` | `False` | No | Default: `1` |
| `size` | `VARCHAR` | `False` | `False` | `price_configs.size` | None |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `climate_score_table`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `UUID` | `False` | `True` | No | Default: `<function uuid7 at 0xffff8f6e65c0>` |
| `session_id` | `UUID` | `False` | `False` | `user_sessions.id` | None |
| `climate_code` | `VARCHAR(3)` | `False` | `False` | No | None |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `final_user_recommendation`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `UUID` | `False` | `True` | No | Default: `<function uuid7 at 0xffff8f627d80>` |
| `session_id` | `UUID` | `False` | `False` | `user_sessions.id` | None |
| `recommendations` | `TEXT` | `False` | `False` | No | None |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `gender_score_table`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `UUID` | `False` | `True` | No | Default: `<function uuid7 at 0xffff8f6e7380>` |
| `session_id` | `UUID` | `False` | `False` | `user_sessions.id` | None |
| `masculine_score` | `FLOAT` | `False` | `False` | No | Default: `0.5` |
| `feminine_score` | `FLOAT` | `False` | `False` | No | Default: `0.5` |
| `unisex_score` | `FLOAT` | `False` | `False` | No | Default: `0.5` |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `gender_score_table_history`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `UUID` | `False` | `True` | No | Default: `<function uuid7 at 0xffff8f50b420>` |
| `session_id` | `UUID` | `False` | `False` | `user_sessions.id` | None |
| `masculine_score` | `FLOAT` | `False` | `False` | No | Default: `0.5` |
| `feminine_score` | `FLOAT` | `False` | `False` | No | Default: `0.5` |
| `unisex_score` | `FLOAT` | `False` | `False` | No | Default: `0.5` |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `master_accord_table`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `INTEGER` | `False` | `True` | No | None |
| `key` | `VARCHAR` | `False` | `False` | No | None |
| `name` | `VARCHAR` | `False` | `False` | No | None |
| `note_type` | `VARCHAR` | `False` | `False` | No | None |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `master_climate_accord_mapping`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `INTEGER` | `False` | `True` | No | None |
| `climate_key` | `VARCHAR` | `False` | `False` | `master_climate_table.key` | None |
| `accord_key` | `VARCHAR` | `False` | `False` | `master_accord_table.key` | None |
| `breach_count` | `INTEGER` | `False` | `False` | No | Default: `0` |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `master_climate_table`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `INTEGER` | `False` | `True` | No | None |
| `key` | `VARCHAR` | `False` | `False` | No | None |
| `name` | `VARCHAR` | `False` | `False` | No | None |
| `description` | `TEXT` | `True` | `False` | No | None |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `master_gender_table`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `INTEGER` | `False` | `True` | No | None |
| `accord_key` | `VARCHAR` | `False` | `False` | `master_accord_table.key` | None |
| `unisex_value` | `DOUBLE` | `False` | `False` | No | Default: `0.0` |
| `female_value` | `DOUBLE` | `False` | `False` | No | Default: `0.0` |
| `male_value` | `DOUBLE` | `False` | `False` | No | Default: `0.0` |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `master_perception_accord_mapping`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `INTEGER` | `False` | `True` | No | None |
| `perception_key` | `VARCHAR` | `False` | `False` | `master_perception_table.key` | None |
| `accord_key` | `VARCHAR` | `False` | `False` | `master_accord_table.key` | None |
| `score_level` | `VARCHAR` | `False` | `False` | No | None |
| `score_value` | `FLOAT` | `False` | `False` | No | None |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `master_perception_table`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `INTEGER` | `False` | `True` | No | None |
| `key` | `VARCHAR` | `False` | `False` | No | None |
| `name` | `VARCHAR` | `False` | `False` | No | None |
| `description` | `TEXT` | `True` | `False` | No | None |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `master_personality_accord_mapping`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `INTEGER` | `False` | `True` | No | None |
| `personality_key` | `VARCHAR` | `False` | `False` | `master_personality_table.key` | None |
| `accord_key` | `VARCHAR` | `False` | `False` | `master_accord_table.key` | None |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `master_personality_table`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `INTEGER` | `False` | `True` | No | None |
| `key` | `VARCHAR` | `False` | `False` | No | None |
| `name` | `VARCHAR` | `False` | `False` | No | None |
| `description` | `TEXT` | `True` | `False` | No | None |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `master_sensitivity_accord_mapping`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `INTEGER` | `False` | `True` | No | None |
| `sensitivity_key` | `VARCHAR` | `False` | `False` | `master_sensitivity_table.key` | None |
| `accord_key` | `VARCHAR` | `False` | `False` | `master_accord_table.key` | None |
| `is_flagged` | `INTEGER` | `False` | `False` | No | Default: `0` |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `master_sensitivity_table`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `INTEGER` | `False` | `True` | No | None |
| `key` | `VARCHAR` | `False` | `False` | No | None |
| `name` | `VARCHAR` | `False` | `False` | No | None |
| `description` | `TEXT` | `True` | `False` | No | None |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `master_zone_climate_table`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `INTEGER` | `False` | `True` | No | None |
| `zone_id` | `VARCHAR` | `False` | `False` | `master_zone_table.zone_id` | None |
| `month_number` | `INTEGER` | `False` | `False` | No | None |
| `avg_temperature` | `DOUBLE` | `False` | `False` | No | None |
| `avg_humidity` | `DOUBLE` | `False` | `False` | No | None |
| `avg_rainfall` | `DOUBLE` | `False` | `False` | No | None |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `master_zone_table`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `INTEGER` | `False` | `True` | No | None |
| `zone_id` | `VARCHAR` | `False` | `False` | No | None |
| `zone_name` | `VARCHAR` | `False` | `False` | No | None |
| `latitude` | `DOUBLE` | `False` | `False` | No | None |
| `longitude` | `DOUBLE` | `False` | `False` | No | None |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `occasion_table`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `UUID` | `False` | `True` | No | Default: `<function uuid7 at 0xffff8f5da700>` |
| `session_id` | `UUID` | `False` | `False` | `user_sessions.id` | None |
| `oc_1` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_2` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_3` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_4` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_5` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_6` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_7` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_8` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_9` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_10` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_11` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_12` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_13` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_14` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_15` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_16` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_17` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_18` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_19` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_20` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_21` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_22` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_23` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_24` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_25` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_26` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_27` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_28` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_29` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_30` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_31` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_32` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_33` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_34` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_35` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_36` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_37` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_38` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_39` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_40` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_41` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_42` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_43` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_44` | `BOOLEAN` | `True` | `False` | No | None |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `occasion_table_history`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `UUID` | `False` | `True` | No | Default: `<function uuid7 at 0xffff8f742b60>` |
| `session_id` | `UUID` | `False` | `False` | `user_sessions.id` | None |
| `oc_1` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_2` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_3` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_4` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_5` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_6` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_7` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_8` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_9` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_10` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_11` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_12` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_13` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_14` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_15` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_16` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_17` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_18` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_19` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_20` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_21` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_22` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_23` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_24` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_25` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_26` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_27` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_28` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_29` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_30` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_31` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_32` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_33` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_34` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_35` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_36` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_37` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_38` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_39` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_40` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_41` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_42` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_43` | `BOOLEAN` | `True` | `False` | No | None |
| `oc_44` | `BOOLEAN` | `True` | `False` | No | None |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `order_items`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `UUID` | `False` | `True` | No | Default: `<function uuid7 at 0xffff8f4d0040>` |
| `order_id` | `UUID` | `False` | `False` | `orders.id` | None |
| `size` | `VARCHAR` | `False` | `False` | No | None |
| `qty` | `INTEGER` | `False` | `False` | No | Default: `1` |
| `price` | `NUMERIC(10, 2)` | `False` | `False` | No | None |
| `combo_name` | `VARCHAR` | `False` | `False` | No | None |
| `description` | `TEXT` | `False` | `False` | No | None |
| `accord_1_id` | `VARCHAR` | `False` | `False` | No | None |
| `accord_1_volume_ml` | `NUMERIC(5, 2)` | `False` | `False` | No | None |
| `accord_2_id` | `VARCHAR` | `True` | `False` | No | None |
| `accord_2_volume_ml` | `NUMERIC(5, 2)` | `True` | `False` | No | None |
| `accord_3_id` | `VARCHAR` | `True` | `False` | No | None |
| `accord_3_volume_ml` | `NUMERIC(5, 2)` | `True` | `False` | No | None |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `orders`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `UUID` | `False` | `True` | No | Default: `<function uuid7 at 0xffff8f5a8ae0>` |
| `user_id` | `UUID` | `False` | `False` | `users.id` | None |
| `session_id` | `UUID` | `False` | `False` | `user_sessions.id` | None |
| `address_id` | `UUID` | `False` | `False` | `addresses.id` | None |
| `total_amount` | `NUMERIC(10, 2)` | `False` | `False` | No | None |
| `delivery_charge` | `NUMERIC(10, 2)` | `False` | `False` | No | None |
| `payable_amount` | `NUMERIC(10, 2)` | `False` | `False` | No | None |
| `status` | `VARCHAR` | `False` | `False` | No | Default: `pending_payment` |
| `razorpay_order_id` | `VARCHAR` | `True` | `False` | No | None |
| `razorpay_payment_id` | `VARCHAR` | `True` | `False` | No | None |
| `razorpay_signature` | `VARCHAR` | `True` | `False` | No | None |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `perception_score_table`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `UUID` | `False` | `True` | No | Default: `<function uuid7 at 0xffff8f624680>` |
| `session_id` | `UUID` | `False` | `False` | `user_sessions.id` | None |
| `p_1` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_2` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_3` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_4` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_5` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_6` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_7` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_8` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_9` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_10` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_11` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_12` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_13` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_14` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_15` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_16` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_17` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_18` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_19` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_20` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_21` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_22` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `perception_score_table_history`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `UUID` | `False` | `True` | No | Default: `<function uuid7 at 0xffff8f5aa160>` |
| `session_id` | `UUID` | `False` | `False` | `user_sessions.id` | None |
| `p_1` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_2` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_3` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_4` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_5` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_6` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_7` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_8` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_9` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_10` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_11` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_12` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_13` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_14` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_15` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_16` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_17` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_18` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_19` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_20` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_21` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `p_22` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `personality_score_table`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `UUID` | `False` | `True` | No | Default: `<function uuid7 at 0xffff8f710cc0>` |
| `session_id` | `UUID` | `False` | `False` | `user_sessions.id` | None |
| `pr_1` | `INTEGER` | `False` | `False` | No | Default: `0` |
| `pr_2` | `INTEGER` | `False` | `False` | No | Default: `0` |
| `pr_3` | `INTEGER` | `False` | `False` | No | Default: `0` |
| `pr_4` | `INTEGER` | `False` | `False` | No | Default: `0` |
| `pr_5` | `INTEGER` | `False` | `False` | No | Default: `0` |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `personality_score_table_history`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `UUID` | `False` | `True` | No | Default: `<function uuid7 at 0xffff8f47da80>` |
| `session_id` | `UUID` | `False` | `False` | `user_sessions.id` | None |
| `pr_1` | `INTEGER` | `False` | `False` | No | Default: `0` |
| `pr_2` | `INTEGER` | `False` | `False` | No | Default: `0` |
| `pr_3` | `INTEGER` | `False` | `False` | No | Default: `0` |
| `pr_4` | `INTEGER` | `False` | `False` | No | Default: `0` |
| `pr_5` | `INTEGER` | `False` | `False` | No | Default: `0` |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `pincode_city_state_mapping_table`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `INTEGER` | `False` | `True` | No | None |
| `pincode` | `VARCHAR(6)` | `False` | `False` | No | None |
| `city` | `VARCHAR` | `False` | `False` | No | None |
| `state` | `VARCHAR` | `False` | `False` | No | None |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `pincode_zoneid_mapping_table`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `INTEGER` | `False` | `True` | No | None |
| `pincode` | `VARCHAR(6)` | `False` | `False` | No | None |
| `latitude` | `DOUBLE` | `False` | `False` | No | None |
| `longitude` | `DOUBLE` | `False` | `False` | No | None |
| `zone_id` | `VARCHAR` | `False` | `False` | `master_zone_table.zone_id` | None |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `pre_cart_items`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `UUID` | `False` | `True` | No | Default: `<function uuid7 at 0xffff8f4d1440>` |
| `user_id` | `UUID` | `False` | `False` | `users.id` | None |
| `session_id` | `UUID` | `False` | `False` | `user_sessions.id` | None |
| `recommendation_rank` | `SMALLINT` | `False` | `False` | No | None |
| `is_default_selected` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `accord_1_id` | `VARCHAR` | `False` | `False` | No | None |
| `accord_1_volume_ml` | `NUMERIC(5, 2)` | `False` | `False` | No | None |
| `accord_2_id` | `VARCHAR` | `True` | `False` | No | None |
| `accord_2_volume_ml` | `NUMERIC(5, 2)` | `True` | `False` | No | None |
| `accord_3_id` | `VARCHAR` | `True` | `False` | No | None |
| `accord_3_volume_ml` | `NUMERIC(5, 2)` | `True` | `False` | No | None |
| `quantity` | `INTEGER` | `False` | `False` | No | Default: `1` |
| `combo_name` | `VARCHAR` | `False` | `False` | No | None |
| `description` | `TEXT` | `False` | `False` | No | None |
| `justification` | `TEXT` | `False` | `False` | No | None |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `price_configs`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `size` | `VARCHAR` | `False` | `True` | No | None |
| `price` | `NUMERIC(10, 2)` | `False` | `False` | No | None |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `sensitivity_filter_history`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `UUID` | `False` | `True` | No | Default: `<function uuid7 at 0xffff8f47fa60>` |
| `session_id` | `UUID` | `False` | `False` | `user_sessions.id` | None |
| `has_migraine_issues` | `BOOLEAN` | `True` | `False` | No | None |
| `has_respiratory_issues` | `BOOLEAN` | `True` | `False` | No | None |
| `has_skin_sensitivity` | `BOOLEAN` | `True` | `False` | No | None |
| `has_strong_smell_discomfort` | `BOOLEAN` | `True` | `False` | No | None |
| `has_body_odour_concern` | `BOOLEAN` | `True` | `False` | No | None |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `sensitivity_filters`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `UUID` | `False` | `True` | No | Default: `<function uuid7 at 0xffff8f64a520>` |
| `session_id` | `UUID` | `False` | `False` | `user_sessions.id` | None |
| `has_migraine_issues` | `BOOLEAN` | `True` | `False` | No | None |
| `has_respiratory_issues` | `BOOLEAN` | `True` | `False` | No | None |
| `has_skin_sensitivity` | `BOOLEAN` | `True` | `False` | No | None |
| `has_strong_smell_discomfort` | `BOOLEAN` | `True` | `False` | No | None |
| `has_body_odour_concern` | `BOOLEAN` | `True` | `False` | No | None |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `user_accord_score_table`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `UUID` | `False` | `True` | No | Default: `<function uuid7 at 0xffff8f47f560>` |
| `session_id` | `UUID` | `False` | `False` | `user_sessions.id` | None |
| `accord_scores` | `JSONB` | `False` | `False` | No | Default: `<function dict at 0xffff8f47f600>` |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `user_addresses`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `UUID` | `False` | `True` | No | Default: `<function uuid7 at 0xffff8f64bba0>` |
| `user_id` | `UUID` | `False` | `False` | `users.id` | None |
| `address_id` | `UUID` | `False` | `False` | `addresses.id` | None |
| `is_default` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `user_sessions`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `UUID` | `False` | `True` | No | Default: `<function uuid7 at 0xffff8f4a6b60>` |
| `user_id` | `UUID` | `False` | `False` | `users.id` | None |
| `current_stage` | `VARCHAR` | `True` | `False` | No | None |
| `pincode` | `VARCHAR(10)` | `True` | `False` | No | None |
| `status` | `VARCHAR(9)` | `False` | `False` | No | Default: `SessionStatus.ACTIVE` |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


### `users`

| Column | Type | Nullable | Primary Key | Foreign Key | Default / Server Default |
|---|---|---|---|---|---|
| `id` | `UUID` | `False` | `True` | No | Default: `<function uuid7 at 0xffff8f6e60c0>` |
| `phone_number` | `VARCHAR(15)` | `False` | `False` | No | None |
| `is_verified` | `BOOLEAN` | `False` | `False` | No | Default: `False` |
| `created_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |
| `updated_at` | `TIMESTAMP` | `False` | `False` | No | Server Default: `now()` |


