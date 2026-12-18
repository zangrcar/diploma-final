package route.entity;

import lombok.AllArgsConstructor;
import lombok.Data;

/**
 * @author fdse
 */
@Data
@AllArgsConstructor
public class RouteInfo {
    private String id;

    private String startStation;

    private String endStation;

    @javax.validation.constraints.NotNull
    @io.swagger.v3.oas.annotations.media.Schema(description = "Comma-separated station ids, e.g. a,b,c. Must have as many elements as distanceList.")
    private String stationList;

    @javax.validation.constraints.NotNull
    @io.swagger.v3.oas.annotations.media.Schema(description = "Comma-separated integer distances, e.g. 0,350,1000; same number of elements as stationList.")
    private String distanceList;

    public RouteInfo() {
        //Default Constructor
    }

}
