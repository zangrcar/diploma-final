package preserve.entity;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;

import java.util.Date;

/**
 * @author fdse
 */
@Data
@AllArgsConstructor
@Builder
@io.swagger.v3.oas.annotations.media.Schema(description = "Validated reservation request")
public class OrderTicketsInfo {
    @javax.validation.constraints.NotNull
    @io.swagger.v3.oas.annotations.media.Schema(format = "uuid", description = "Parsed with java.util.UUID.fromString; canonical UUIDs are expected (Java 8 also tolerates some non-canonical forms such as 1-2-3-4-5). Unparseable values make the operation fail.")
    private String accountId;

    @javax.validation.constraints.NotNull
    @io.swagger.v3.oas.annotations.media.Schema(format = "uuid", description = "Parsed with java.util.UUID.fromString; canonical UUIDs are expected (Java 8 also tolerates some non-canonical forms such as 1-2-3-4-5). Unparseable values make the operation fail.")
    private String contactsId;

    @javax.validation.constraints.NotNull
    private String tripId;

    private int seatType;

    @javax.validation.constraints.NotNull
    @io.swagger.v3.oas.annotations.media.Schema(description = "Serialized as epoch milliseconds; on input ISO-8601 date/time strings (e.g. 2030-01-15 or 2030-01-15T08:00:00.000+0000) are also accepted.")
    private Date date;

    @javax.validation.constraints.NotNull
    private String from;

    @javax.validation.constraints.NotNull
    private String to;

    @javax.validation.constraints.Min(0)
    @javax.validation.constraints.Max(1)
    @io.swagger.v3.oas.annotations.media.Schema(allowableValues = {"0", "1"}, defaultValue = "0", description = "0 = no assurance, 1 = traffic accident assurance (the only AssuranceType)")
    private int assurance;


    private int foodType = 0;

    private String stationName;

    private String storeName;

    private String foodName;

    private double foodPrice;


    private String handleDate;

    private String consigneeName = "";

    private String consigneePhone = "";

    private double consigneeWeight;

    private boolean isWithin;


    public OrderTicketsInfo() {
        //Default Constructor
    }
}
