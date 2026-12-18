package inside_payment.entity;

import lombok.AllArgsConstructor;
import lombok.Data;

/**
 * @author fdse
 */
@Data
@AllArgsConstructor
@io.swagger.v3.oas.annotations.media.Schema(description = "Internal payment request")
public class PaymentInfo {
    public PaymentInfo(){
        //Default Constructor
    }

    private String userId;
    @javax.validation.constraints.NotNull
    @io.swagger.v3.oas.annotations.media.Schema(format = "uuid", description = "Parsed with java.util.UUID.fromString; canonical UUIDs are expected (Java 8 also tolerates some non-canonical forms such as 1-2-3-4-5). Unparseable values make the operation fail.")
    private String orderId;
    @javax.validation.constraints.NotNull
    private String tripId;
    @io.swagger.v3.oas.annotations.media.Schema(description = "Ignored by POST /inside_payment: the amount is taken from the order")
    private String price;

}
