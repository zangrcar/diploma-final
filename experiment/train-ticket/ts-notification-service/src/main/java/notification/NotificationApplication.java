package notification;

import io.swagger.v3.oas.models.media.IntegerSchema;
import org.springdoc.core.SpringDocUtils;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * @author fdse
 */
@SpringBootApplication
public class NotificationApplication{
    public static void main(String[] args) {
        SpringApplication.run(NotificationApplication.class, args);
    }
}