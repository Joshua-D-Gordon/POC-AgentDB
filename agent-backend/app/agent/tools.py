TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "db_read",
            "description": "Read rows from a database table with optional equality filters. Returns matching rows.",
            "parameters": {
                "type": "object",
                "properties": {
                    "table": {
                        "type": "string",
                        "description": "The table name to read from.",
                    },
                    "filters": {
                        "type": "object",
                        "description": "Column-value pairs to filter by (equality match). Optional.",
                        "additionalProperties": True,
                    },
                },
                "required": ["table"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "db_write",
            "description": "Insert a new row into a database table. Returns the created row with its generated ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "table": {
                        "type": "string",
                        "description": "The table name to insert into.",
                    },
                    "data": {
                        "type": "object",
                        "description": "Column-value pairs for the new row.",
                    },
                },
                "required": ["table", "data"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "db_update",
            "description": "Update an existing row by its UUID. Returns the updated row.",
            "parameters": {
                "type": "object",
                "properties": {
                    "table": {
                        "type": "string",
                        "description": "The table name to update.",
                    },
                    "id": {
                        "type": "string",
                        "description": "UUID of the row to update.",
                    },
                    "data": {
                        "type": "object",
                        "description": "Column-value pairs to update.",
                    },
                },
                "required": ["table", "id", "data"],
            },
        },
    },
]
