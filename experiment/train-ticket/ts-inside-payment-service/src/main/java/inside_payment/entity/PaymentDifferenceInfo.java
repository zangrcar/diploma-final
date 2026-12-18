package inside_payment.entity;

import lombok.Data;

/**
 * Request-only body of POST /inside_payment/difference. Same JSON properties and Java types as {@link PaymentInfo};
 * mapped to PaymentInfo so the service-layer interface stays unchanged.
 */
@Data
@io.swagger.v3.oas.annotations.media.Schema(description = "Price-difference payment request")
public class PaymentDifferenceInfo {

    private String userId;

    private String orderId;

    private String tripId;

    @javax.validation.constraints.NotNull
    @io.swagger.v3.oas.annotations.media.Schema(description = "Amount parsed with java.math.BigDecimal(String), e.g. 12.5, -3 or 1E+2")
    private String price;

    public PaymentDifferenceInfo() {
        //Default Constructor
    }

    public PaymentInfo toPaymentInfo() {
        PaymentInfo p = new PaymentInfo();
        p.setUserId(userId);
        p.setOrderId(orderId);
        p.setTripId(tripId);
        p.setPrice(price);
        return p;
    }
}
