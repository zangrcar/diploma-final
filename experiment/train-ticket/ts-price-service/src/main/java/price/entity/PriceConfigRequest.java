package price.entity;

import lombok.Data;

import java.util.UUID;

/**
 * Request-only body of POST /prices and PUT /prices. Same JSON properties, Java types and defaults as
 * {@link PriceConfig}; DELETE /prices and all responses keep using PriceConfig without validation.
 */
@Data
@io.swagger.v3.oas.annotations.media.Schema(description = "Price configuration for a route and train type (create/update request)")
public class PriceConfigRequest {

    private UUID id;

    private String trainType;

    private String routeId;

    @javax.validation.constraints.DecimalMin("0.0")
    @io.swagger.v3.oas.annotations.media.Schema(defaultValue = "0.0")
    private double basicPriceRate;

    @javax.validation.constraints.DecimalMin("0.0")
    @io.swagger.v3.oas.annotations.media.Schema(defaultValue = "0.0")
    private double firstClassPriceRate;

    public PriceConfigRequest() {
        //Empty Constructor
    }

    public PriceConfig toPriceConfig() {
        PriceConfig p = new PriceConfig();
        p.setId(id);
        p.setTrainType(trainType);
        p.setRouteId(routeId);
        p.setBasicPriceRate(basicPriceRate);
        p.setFirstClassPriceRate(firstClassPriceRate);
        return p;
    }
}
