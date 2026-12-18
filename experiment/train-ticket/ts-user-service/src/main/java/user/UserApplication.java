package user;

import io.swagger.v3.oas.models.media.IntegerSchema;
import org.springdoc.core.SpringDocUtils;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.cloud.client.circuitbreaker.EnableCircuitBreaker;

/**
 * @author fdse
 */
@SpringBootApplication
@EnableCircuitBreaker
public class UserApplication {
    static {
        SpringDocUtils.getConfig().replaceWithSchema(java.util.Date.class, new IntegerSchema().format("int64"));
    }

    public static void main(String[] args) {
        SpringApplication.run(UserApplication.class, args);
    }
}
