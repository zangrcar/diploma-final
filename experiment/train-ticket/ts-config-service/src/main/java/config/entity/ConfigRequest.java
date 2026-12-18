package config.entity;

import lombok.Data;

/**
 * Request-only body of POST /configs and PUT /configs. Same JSON properties, Java types and constructor defaults
 * as {@link Config}. Config itself is never validated (its upstream @NotNull on value stays dormant).
 */
@Data
@io.swagger.v3.oas.annotations.media.Schema(description = "Configuration entry (create/update request)")
public class ConfigRequest {

    @javax.validation.constraints.NotNull
    @javax.validation.constraints.Size(min = 1)
    @io.swagger.v3.oas.annotations.media.Schema(description = "Configuration key (MongoDB @Id)")
    private String name;

    @io.swagger.v3.oas.annotations.media.Schema(description = "Defaults to the empty string when absent (an empty OpenAPI default is not rendered by swagger-core)")
    private String value;

    private String description;

    public ConfigRequest() {
        this.name = "";
        this.value = "";
    }

    public Config toConfig() {
        return new Config(name, value, description);
    }
}
