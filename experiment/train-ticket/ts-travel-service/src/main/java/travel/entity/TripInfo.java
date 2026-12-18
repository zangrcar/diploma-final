package travel.entity;

import lombok.AllArgsConstructor;
import lombok.Data;

import javax.validation.Valid;
import javax.validation.constraints.NotNull;
import java.util.Date;

/**
 * @author fdse
 */
@Data
@AllArgsConstructor
public class TripInfo {

    @Valid
    @NotNull
    @io.swagger.v3.oas.annotations.media.Schema(minLength = 1, description = "Missing or empty values return a bare empty list")
    private String startingPlace;

    @Valid
    @NotNull
    @io.swagger.v3.oas.annotations.media.Schema(minLength = 1, description = "Missing or empty values return a bare empty list")
    private String endPlace;

    @Valid
    @io.swagger.v3.oas.annotations.media.Schema(description = "Defaults to the current time when absent. Serialized as epoch milliseconds; ISO-8601 strings are also accepted on input.")
    private Date departureTime;

    public TripInfo(){
        //Default Constructor
        this.startingPlace = "";
        this.endPlace = "";
        this.departureTime = new Date();
    }

}
