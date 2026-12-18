package travel.entity;

import lombok.Data;

import java.util.Date;

/**
 * @author fdse
 */
@Data
public class TravelInfo {

    @javax.validation.constraints.NotNull
    private String tripId;

    private String trainTypeId;

    private String routeId;

    private String startingStationId;

    private String stationsId;

    private String terminalStationId;

    @io.swagger.v3.oas.annotations.media.Schema(description = "Serialized as epoch milliseconds; on input ISO-8601 date/time strings (e.g. 2030-01-15 or 2030-01-15T08:00:00.000+0000) are also accepted.")
    private Date startingTime;

    @io.swagger.v3.oas.annotations.media.Schema(description = "Serialized as epoch milliseconds; on input ISO-8601 date/time strings (e.g. 2030-01-15 or 2030-01-15T08:00:00.000+0000) are also accepted.")
    private Date endTime;

    public TravelInfo() {
        //Default Constructor
    }

}
