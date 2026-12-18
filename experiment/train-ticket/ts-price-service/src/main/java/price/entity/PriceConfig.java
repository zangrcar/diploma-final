package price.entity;

import lombok.AllArgsConstructor;
import lombok.Data;
import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.mapping.Document;
import java.util.UUID;

/**
 * @author fdse
 */
@Data
@AllArgsConstructor
@Document(collection="price_config")
@io.swagger.v3.oas.annotations.media.Schema(description = "Price configuration for a route and train type")
public class PriceConfig {

    @Id
    @io.swagger.v3.oas.annotations.media.Schema(requiredMode = io.swagger.v3.oas.annotations.media.Schema.RequiredMode.REQUIRED, description = "Lookup key; DELETE /prices uses only this property")
    private UUID id;

    @io.swagger.v3.oas.annotations.media.Schema(nullable = true, description = "null when absent from the request; DELETE /prices echoes the request body, which only requires id")
    private String trainType;

    @io.swagger.v3.oas.annotations.media.Schema(nullable = true, description = "null when absent from the request; DELETE /prices echoes the request body, which only requires id")
    private String routeId;

    private double basicPriceRate;

    private double firstClassPriceRate;

    public PriceConfig() {
        //Empty Constructor
    }

}
