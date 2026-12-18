package ticketinfo.entity;

import lombok.Data;

import javax.validation.Valid;
import javax.validation.constraints.NotNull;
import java.util.Date;

@Data
public class Trip {
    @Valid
    private TripId tripId;

    @Valid
    @NotNull
    @javax.validation.constraints.Size(min = 1)
    @io.swagger.v3.oas.annotations.media.Schema(description = "Train type id; absent defaults to the empty string and is rejected")
    private String trainTypeId;

    private String routeId;

    //-------------------------------The following variables are temporarily disabled-----------------------
    @Valid
    private String startingStationId;

    //Intermediate stops. In the initial version, there was only one stop, that is, only one stop and one terminal. In the later version, the stops were expanded to several stops.
    @Valid
    private String stationsId;

    @Valid
    private String terminalStationId;

    @Valid
    @io.swagger.v3.oas.annotations.media.Schema(description = "Serialized as epoch milliseconds; on input ISO-8601 date/time strings (e.g. 2030-01-15 or 2030-01-15T08:00:00.000+0000) are also accepted.")
    private Date startingTime;

    @Valid
    @io.swagger.v3.oas.annotations.media.Schema(description = "Serialized as epoch milliseconds; on input ISO-8601 date/time strings (e.g. 2030-01-15 or 2030-01-15T08:00:00.000+0000) are also accepted.")
    private Date endTime;

    public Trip(TripId tripId, String trainTypeId, String startingStationId, String stationsId, String terminalStationId, Date startingTime, Date endTime) {
        this.tripId = tripId;
        this.trainTypeId = trainTypeId;
        this.startingStationId = startingStationId;
        this.stationsId = stationsId;
        this.terminalStationId = terminalStationId;
        this.startingTime = startingTime;
        this.endTime = endTime;
    }

    public Trip(TripId tripId, String trainTypeId, String routeId) {
        this.tripId = tripId;
        this.trainTypeId = trainTypeId;
        this.routeId = routeId;
        this.startingStationId = "";
        this.terminalStationId = "";
        this.startingTime = new Date();
        this.endTime = new Date();
    }

    public Trip(){
        //Default Constructor
        this.trainTypeId = "";
        this.startingStationId = "";
        this.terminalStationId = "";
        this.startingTime = new Date();
        this.endTime = new Date();
    }

}
