package other.entity;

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
public class Seat {
    @Valid
    @io.swagger.v3.oas.annotations.media.Schema(description = "Defaults to the current time when absent. Serialized as epoch milliseconds; ISO-8601 strings are also accepted on input.")
    private Date travelDate;

    @Valid
    @NotNull
    private String trainNumber;

    @Valid
    private String startStation;

    @Valid
    private String destStation;

    @Valid
    private int seatType;

    public Seat(){
        //Default Constructor
        this.travelDate = new Date();
        this.trainNumber = "";
        this.startStation = "";
        this.destStation = "";
        this.seatType = 0;
    }

}
