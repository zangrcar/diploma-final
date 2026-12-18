package fdse.microservice.entity;

import lombok.AllArgsConstructor;
import lombok.Data;

import java.util.Date;

/**
 * @author fdse
 */
@Data
@AllArgsConstructor
public class Travel {

    @javax.validation.constraints.NotNull
    @javax.validation.Valid
    private Trip trip;
    private String startingPlace;
    private String endPlace;
    @io.swagger.v3.oas.annotations.media.Schema(description = "Serialized as epoch milliseconds; on input ISO-8601 date/time strings (e.g. 2030-01-15 or 2030-01-15T08:00:00.000+0000) are also accepted.")
    private Date departureTime;

    public Travel(){
        //Default Constructor
    }

}
