package travel.entity;

import lombok.Data;

import java.util.Date;

/**
 * @author fdse
 */
@Data
public class TripAllDetailInfo {

    @javax.validation.constraints.NotNull
    private String tripId;

    @javax.validation.constraints.NotNull
    @io.swagger.v3.oas.annotations.media.Schema(description = "Serialized as epoch milliseconds; on input ISO-8601 date/time strings (e.g. 2030-01-15 or 2030-01-15T08:00:00.000+0000) are also accepted.")
    private Date travelDate;

    @javax.validation.constraints.NotNull
    private String from;

    @javax.validation.constraints.NotNull
    private String to;

    public TripAllDetailInfo() {
        //Default Constructor
    }

}
